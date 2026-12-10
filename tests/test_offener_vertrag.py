"""Contract without an end, older than a year (taken over from weskona/tariffy 1.33.3/1.33.4, #141 there): the
projection is the consumption of the last 365 days, and the instalment advice fits one year."""

from __future__ import annotations

from datetime import date
from unittest.mock import patch

import pytest

from custom_components.tariffy import panel

from .test_panel import frontend_env  # noqa: F401  (fixture)

COORDINATOR = "custom_components.tariffy.coordinator"
NETZ = "sensor.netz"
# start 1 Oct 2025, today 8 Dec 2026: 433 days, 5400 kWh so far
OFFEN = {
    "sparte": "electricity", "anbieter": "Stadtwerke", "arbeitspreis": 0.30, "grundpreis": 10.0, "abschlag": 100.0,
    "beginn": "2025-10-01", "verbrauch_sensor": NETZ, "erinnerung_monate": "0",
}
HEUTE = "2026-12-08"
BISHER = 5400.0
ALT = round(BISHER / 433 * 365, 1)  # the old calculation: the mean since the start, on 365 days


def _statistik(vor_einem_jahr: float | None):
    """Meter sum at the start (1000) and 365 days ago; None = no statistics for that day."""
    async def fake(_hass, _entity, tag):
        if tag == date(2025, 10, 1):
            return (1000.0, 1000.0)
        if tag == date(2025, 12, 8):
            return (vor_einem_jahr, vor_einem_jahr)
        return (None, None)

    return fake


async def _setup(contract, data=OFFEN, vor_einem_jahr: float | None = 1400.0):
    with patch(f"{COORDINATOR}._get_historic_value", _statistik(vor_einem_jahr)):
        return await contract.setup(
            data, today=HEUTE, latest=(1000.0 + BISHER, 1000.0 + BISHER), offset=(1000.0, 1000.0),
            sensor_states={NETZ: str(1000.0 + BISHER)},
        )


async def test_an_open_contract_older_than_a_year_uses_the_last_365_days(contract):
    _, d = await _setup(contract)
    assert d["verbrauch_bisher"] == BISHER
    assert d["verbrauch_hochgerechnet"] == pytest.approx(5000.0)  # 6400 - 1400
    assert d["verbrauch_rollierend"] is True


async def test_without_statistics_the_old_calculation_stays(contract):
    _, d = await _setup(contract, vor_einem_jahr=None)
    assert d["verbrauch_hochgerechnet"] == pytest.approx(ALT, abs=0.1)
    assert d["verbrauch_rollierend"] is False


async def test_a_contract_with_an_end_is_not_touched(contract):
    _, d = await _setup(contract, {**OFFEN, "ende": "2027-09-30"})
    assert d["verbrauch_rollierend"] is False


async def test_after_the_first_year_the_advice_fits_one_year(contract):
    _, d = await _setup(contract)
    # one year: 5000 kWh * 0.30 + 12 * 10 = 1620 € -> 135 € a month
    assert d["abschlag_naechste_laufzeit"] == pytest.approx(135.0, abs=0.05)
    assert d["abschlag_anpassung_empfohlen"] == pytest.approx(135.0, abs=0.05)


async def test_the_panel_gets_the_flag(frontend_env, contract, hass):  # noqa: F811
    entry, _ = await _setup(contract)
    assert panel.contract_payload(hass, entry)["verbrauch_rollierend"] is True


async def test_gas_without_a_sensor_names_the_unit_of_its_settings(frontend_env, contract, hass):  # noqa: F811
    """Taken over from weskona/tariffy 1.33.4 (#169 there): the history showed m³ although kWh was chosen."""
    entry, _ = await contract.setup({
        "sparte": "gas", "anbieter": "Gaswerk", "arbeitspreis": 0.10, "grundpreis": 10.0, "abschlag": 80.0,
        "beginn": "2026-01-01", "gas_einheit": "kWh", "erinnerung_monate": "0",
    })
    assert panel.contract_payload(hass, entry)["verbrauch_einheit"] == "kWh"
