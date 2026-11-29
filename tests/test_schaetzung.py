"""Ohne Zaehler: Verbrauch bisher aus dem Jahresverbrauch schaetzen (Kosten bisher, Saldo, Prognose)."""

from __future__ import annotations

from datetime import date

import pytest

from custom_components.tariffy.prognose import geschaetzter_verbrauch

from .test_coordinator import STROM
from .test_objekte import _add, _statistics  # noqa: F401  (fixture)

OHNE = {k: v for k, v in STROM.items() if k != "verbrauch_sensor"}
SUEWAG = {
    **OHNE, "sparte": "electricity", "anbieter": "Suewag", "beginn": "2026-06-01", "erste_zahlung": "2026-06-01",
    "arbeitspreis": 0.3, "grundpreis": 12.61, "abschlag": 100.0, "jahresverbrauch": 3600.0, "prognose": "durchschnitt",
}
SUEWAG.pop("ende", None)


def test_linear_and_seasonal():
    assert geschaetzter_verbrauch(3650, "electricity", False, date(2026, 1, 1), date(2026, 1, 11)) == 100.0
    winter = geschaetzter_verbrauch(10000, "gas", True, date(2026, 1, 1), date(2026, 2, 1))
    sommer = geschaetzter_verbrauch(10000, "gas", True, date(2026, 7, 1), date(2026, 8, 1))
    assert winter > 3 * sommer
    jahr = geschaetzter_verbrauch(10000, "gas", True, date(2026, 1, 1), date(2027, 1, 1))
    assert jahr == pytest.approx(10000, abs=1)
    assert geschaetzter_verbrauch(10000, "water", True, date(2026, 1, 1), date(2026, 1, 1)) == 0.0


async def test_costs_and_balance_without_a_meter(hass, freezer):
    freezer.move_to("2026-11-29 12:00:00+01:00")
    entry = await _add(hass, "Strom", SUEWAG)
    d = entry.runtime_data.data
    tage = (date(2026, 11, 29) - date(2026, 6, 1)).days
    assert d["verbrauch_geschaetzt"] is True
    assert d["verbrauch_bisher"] == round(3600 * tage / 365, 1)
    assert d["kosten_bisher"] is not None and d["kosten_bisher"] > 12.61 * 5  # base price and energy
    assert d["guthaben_bisher"] is not None
    assert d["prognose_real"] is not None
    # the archived term is marked as estimated
    assert entry.runtime_data._historie_eintrag(date(2026, 11, 29))["geschaetzt"] is True  # noqa: SLF001


async def test_option_off_and_with_a_sensor(hass, freezer):
    freezer.move_to("2026-11-29 12:00:00+01:00")
    aus = await _add(hass, "Strom aus", {**SUEWAG, "verbrauch_schaetzen": False})
    assert aus.runtime_data.data["verbrauch_geschaetzt"] is False
    assert aus.runtime_data.data["kosten_bisher"] is None
    hass.states.async_set("sensor.zaehler", "100", {"state_class": "total_increasing", "unit_of_measurement": "kWh"})
    mit = await _add(hass, "Strom Sensor", {**SUEWAG, "verbrauch_sensor": "sensor.zaehler"})
    assert mit.runtime_data.data["verbrauch_geschaetzt"] is False


async def test_no_warning_from_an_estimate(hass, freezer):
    freezer.move_to("2026-11-29 12:00:00+01:00")
    entry = await _add(hass, "Strom", {**SUEWAG, "abschlag": 10.0, "abschlag_warnung": True})
    assert entry.runtime_data.data["prognose_real"] < -50
    assert entry.runtime_data.data["abschlag_warnung_aktiv"] is False


async def test_gas_in_cubic_metres(hass, freezer):
    freezer.move_to("2026-11-29 12:00:00+01:00")
    gas = {**SUEWAG, "sparte": "gas", "gas_einheit": "m³", "jahresverbrauch": 1415.0, "brennwert": 11.0,
           "zustandszahl": 0.95, "arbeitspreis": 0.1223, "grundpreis": 9.03}
    entry = await _add(hass, "Gas", gas)
    d = entry.runtime_data.data
    assert d["verbrauch_geschaetzt"] is True
    m3 = d["verbrauch_bisher"]
    monate = (date(2026, 11, 29) - date(2026, 6, 1)).days / 30.436875
    erwartet = m3 * 11.0 * 0.95 * 0.1223 + 9.03 * monate
    assert d["kosten_bisher"] == pytest.approx(erwartet, rel=0.01)
