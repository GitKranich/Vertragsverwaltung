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


async def test_without_a_meter_only_the_forecast_is_sent(hass):
    ergebnis = await verlauf.verlauf(hass, {}, {"sparte": "electricity", "prognose_monate": []}, heute=date(2026, 3, 1))
    assert ergebnis == {"monate": [], "tage": [], "prognose": [], "zaehler": False}
