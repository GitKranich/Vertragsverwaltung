"""Verbrauchsverlauf fuer die Statistik im Panel (verlauf.py, prognose.prognose_monate, tariffy/verlauf)."""

from __future__ import annotations

from datetime import date, datetime, timedelta

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util

from custom_components.tariffy import verlauf
from custom_components.tariffy.prognose import prognose_monate


# der Recorder muss vor hass eingerichtet werden: die autouse-Fixtures aus conftest hier ersetzen
@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(recorder_mock, enable_custom_integrations):
    """Recorder zuerst, dann die eigene Integration."""


@pytest.fixture(autouse=True)
async def _notifications(recorder_mock, hass: HomeAssistant):
    assert await async_setup_component(hass, "persistent_notification", {})


# ------------------------------------------------------------------ reine Funktionen
def test_forecast_spread_evenly_over_the_days_without_monthly_sections():
    monate = prognose_monate(None, date(2026, 11, 16), date(2027, 1, 1), 46.0)
    # 15 Tage im November, 31 im Dezember
    assert monate == [{"monat": "2026-11", "verbrauch": 15.0}, {"monat": "2026-12", "verbrauch": 31.0}]


def test_forecast_uses_the_monthly_sections_of_the_forecast():
    abschnitte = [
        (date(2026, 11, 16), date(2026, 12, 1), 120.0),
        (date(2026, 12, 1), date(2027, 1, 1), 310.5),
    ]
    assert prognose_monate(abschnitte, date(2026, 11, 16), date(2027, 1, 1), 999.0) == [
        {"monat": "2026-11", "verbrauch": 120.0}, {"monat": "2026-12", "verbrauch": 310.5},
    ]


def test_no_forecast_after_the_end_or_without_rest():
    assert prognose_monate(None, date(2027, 1, 1), date(2027, 1, 1), 50.0) == []
    assert prognose_monate(None, date(2026, 6, 1), date(2027, 1, 1), 0.0) == []


def test_two_meters_add_up_and_the_first_period_of_each_is_partial():
    ht = {date(2026, 1, 1): 100.0, date(2026, 2, 1): 90.0}
    nt = {date(2026, 2, 1): 40.0}
    summe, teil = verlauf.zusammenfassen([ht, nt])
    assert summe == {date(2026, 1, 1): 100.0, date(2026, 2, 1): 130.0}
    assert teil == {date(2026, 1, 1), date(2026, 2, 1)}


def test_only_metered_contracts_have_sensors():
    data = {"verbrauch_sensor": "sensor.ht", "verbrauch_sensor_nt": "sensor.nt"}
    assert verlauf.sensoren(data, "electricity_ht_nt") == ["sensor.ht", "sensor.nt"]
    assert verlauf.sensoren(data, "electricity") == ["sensor.ht"]
    assert verlauf.sensoren({}, "gas") == []


# ------------------------------------------------------------------ Kosten je Kalenderzeitraum
ALT = {"beginn": "2025-01-01", "ende": "2025-12-31", "arbeitspreis": 0.30, "grundpreis": 10.0}


def test_price_plan_from_the_history_and_the_running_term_with_its_price_changes():
    entry_data = {
        "_historie": [ALT, {"beginn": "2024-01-01", "ende": "2024-12-31"}],  # ohne Preis: zaehlt nicht
        "_preisaenderungen": [{"datum": "2026-07-01", "arbeitspreis": 0.40}],
    }
    data = {"sparte": "electricity", "beginn": date(2026, 1, 1), "ende": date(2026, 12, 31),
            "arbeitspreis": 0.40, "grundpreis": 12.0}
    # die Vertragsdaten haben den Preis ab Beginn (der Coordinator zeigt den heute gueltigen)
    plan = verlauf.preisplan({**entry_data, "arbeitspreis": 0.35, "grundpreis": 12.0}, data)
    assert [(p["von"], p["bis"], p["arbeitspreis"], p["grundpreis"]) for p in plan] == [
        (date(2025, 1, 1), date(2025, 12, 31), 0.30, 10.0),
        (date(2026, 1, 1), date(2026, 6, 30), 0.35, 12.0),
        (date(2026, 7, 1), date(2026, 12, 31), 0.40, 12.0),
    ]


def test_water_uses_the_price_with_waste_water_and_the_stormwater_fee():
    data = {"sparte": "water", "beginn": date(2026, 1, 1), "ende": None, "arbeitspreis": 2.0,
            "arbeitspreis_gesamt_wasser": 4.5, "grundpreis": 5.0, "niederschlag_jahr": 120.0}
    assert verlauf.preisplan({}, data) == [
        {"von": date(2026, 1, 1), "bis": None, "arbeitspreis": 4.5, "grundpreis": 15.0},
    ]


def test_costs_per_month_year_and_week():
    plan = [
        {"von": date(2025, 1, 1), "bis": date(2025, 12, 31), "arbeitspreis": 0.30, "grundpreis": 10.0},
        {"von": date(2026, 1, 1), "bis": date(2026, 12, 31), "arbeitspreis": 0.40, "grundpreis": 12.0},
    ]
    heute = date(2026, 3, 11)  # ein Mittwoch
    monate = {date(2024, 12, 1): 50.0, date(2025, 6, 1): 300.0, date(2026, 2, 1): 280.0, date(2026, 3, 1): 100.0}
    tage = {heute - timedelta(days=i): 10.0 for i in range(10)}
    prognose = [{"monat": "2026-03", "verbrauch": 200.0}, {"monat": "2026-04", "verbrauch": 270.0}]
    p = verlauf.perioden(monate, tage, {date(2024, 12, 1)}, plan, prognose, heute)

    monat = {m["von"]: m for m in p["monat"]}
    assert p["monat"][0]["von"] == "2026-03-01"  # neueste zuerst
    assert monat["2025-06-01"]["kosten"] == pytest.approx(300 * 0.30 + 30 * 10 / 30.44, abs=0.01)
    assert monat["2026-02-01"]["kosten"] == pytest.approx(280 * 0.40 + 28 * 12 / 30.44, abs=0.01)
    assert monat["2026-03-01"]["teil"] is True  # laufender Monat: bis heute
    assert monat["2026-03-01"]["kosten"] == pytest.approx(100 * 0.40 + 11 * 12 / 30.44, abs=0.01)
    assert monat["2024-12-01"]["kosten"] is None  # kein Preis bekannt

    jahr = {j["von"][:4]: j for j in p["jahr"]}
    assert jahr["2025"]["verbrauch"] == 300 and jahr["2025"]["teil"] is True  # nur ein Monat erfasst
    assert jahr["2024"]["kosten"] is None
    # laufendes Jahr: dazu die Prognose ab morgen (der Rest des Maerz anteilig und der April)
    rest_maerz = 200.0 * 0.40 + 20 * 12 / 30.44
    april = 270.0 * 0.40 + 30 * 12 / 30.44
    assert jahr["2026"]["prognose_verbrauch"] == pytest.approx(380 + 470)
    assert jahr["2026"]["prognose_kosten"] == pytest.approx(jahr["2026"]["kosten"] + rest_maerz + april, abs=0.02)

    wochen = p["woche"]
    assert wochen[0]["von"] == "2026-03-09" and wochen[0]["teil"] is True  # Mo bis heute (Mi)
    assert wochen[0]["verbrauch"] == 30.0
    assert wochen[1]["von"] == "2026-03-02" and wochen[1]["teil"] is False
    assert wochen[1]["kosten"] == pytest.approx(70 * 0.40 + 7 * 12 / 30.44, abs=0.01)


def test_gas_costs_with_the_calorific_value():
    plan = [{"von": date(2026, 1, 1), "bis": None, "arbeitspreis": 0.10, "grundpreis": 0.0}]
    p = verlauf.perioden({date(2026, 1, 1): 100.0}, {}, set(), plan, [], date(2026, 2, 10), faktor=10.0)
    assert p["monat"][0]["kosten"] == pytest.approx(100.0)


# ------------------------------------------------------------------ mit dem Recorder
async def _stunden(hass, sensor: str, einheit: str, von: datetime, stunden: int, je_stunde: float) -> None:
    from homeassistant.components.recorder.models import StatisticMeanType
    from homeassistant.components.recorder.statistics import async_import_statistics

    hass.states.async_set(sensor, "0", {"state_class": "total_increasing", "unit_of_measurement": einheit})
    async_import_statistics(
        hass,
        {
            "has_mean": False, "mean_type": StatisticMeanType.NONE, "has_sum": True, "name": None,
            "source": "recorder", "statistic_id": sensor, "unit_of_measurement": einheit,
            "unit_class": None,
        },
        [
            {"start": von + timedelta(hours=i), "state": je_stunde * (i + 1), "sum": je_stunde * (i + 1)}
            for i in range(stunden)
        ],
    )


async def test_months_and_days_from_the_statistics(hass):
    from pytest_homeassistant_custom_component.components.recorder.common import async_wait_recording_done

    tz = dt_util.get_default_time_zone()
    von = datetime(2026, 1, 1, tzinfo=tz)
    stunden = int((datetime(2026, 3, 11, tzinfo=tz) - von).total_seconds() // 3600)
    await _stunden(hass, "sensor.ht", "kWh", von, stunden, 1.0)
    await _stunden(hass, "sensor.nt", "Wh", von, stunden, 500.0)  # Wh: zaehlt als 0,5 kWh je Stunde
    await async_wait_recording_done(hass)

    data = {
        "sparte": "electricity_ht_nt", "beginn": date(2026, 3, 1), "ende": date(2026, 12, 31),
        "prognose_monate": [{"monat": "2026-04", "verbrauch": 10.0}],
    }
    ergebnis = await verlauf.verlauf(
        hass, {"verbrauch_sensor": "sensor.ht", "verbrauch_sensor_nt": "sensor.nt"}, data, heute=date(2026, 3, 15)
    )
    assert ergebnis["zaehler"] is True
    assert ergebnis["prognose"] == [{"monat": "2026-04", "verbrauch": 10.0}]
    monate = {m["monat"]: m for m in ergebnis["monate"]}
    # "change" eines Monats: Differenz der Summen, also ohne die allererste Stunde der Aufzeichnung
    assert monate["2026-02"]["verbrauch"] == pytest.approx(28 * 24 * 1.5)
    assert monate["2026-02"]["teil"] is False
    assert monate["2026-01"]["teil"] is True  # Beginn der Aufzeichnung
    assert monate["2026-03"]["teil"] is True  # laufender Monat
    tage = {t["tag"]: t["verbrauch"] for t in ergebnis["tage"]}
    assert min(tage) == "2026-03-01"
    assert tage["2026-03-05"] == pytest.approx(24 * 1.5)
    # Wochen des Kostenueberblicks aus den Tageswerten (auch vor Beginn der Laufzeit)
    wochen = {w["von"]: w for w in ergebnis["perioden"]["woche"]}
    assert wochen["2026-02-23"]["verbrauch"] == pytest.approx(7 * 24 * 1.5)
    assert wochen["2026-02-23"]["kosten"] is None  # vor der Laufzeit: kein Preis


async def test_without_a_meter_only_the_forecast_is_sent(hass):
    ergebnis = await verlauf.verlauf(hass, {}, {"sparte": "electricity", "prognose_monate": []}, heute=date(2026, 3, 1))
    assert ergebnis == {
        "monate": [], "tage": [], "prognose": [], "zaehler": False, "perioden": {"jahr": [], "monat": [], "woche": []},
    }
