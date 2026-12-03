"""Verbrauchsverlauf eines Zaehlers fuer die Statistik im Panel.

Liest aus der Langzeitstatistik des Verbrauchssensors (beim Zweizaehlertarif beider Sensoren) die Monatswerte der
letzten Jahre (Heatmap, Monatskurve mit Vorjahr) und die Tageswerte der laufenden Laufzeit (Verlauf seit
Vertragsbeginn) und gibt dazu den Restverbrauch je Monat aus der Prognose des Coordinators. Nur lesend.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
import logging
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .const import CONF_VERBRAUCH_SENSOR, CONF_VERBRAUCH_SENSOR_NT, SPARTE_ELECTRICITY_HT_NT

_LOGGER = logging.getLogger(__name__)

JAHRE_ZURUECK = 10  # so weit zurueck liest die Heatmap Monatswerte
METERED = ("electricity", SPARTE_ELECTRICITY_HT_NT, "gas", "water")


def sensoren(entry_data: dict[str, Any], sparte: str | None) -> list[str]:
    """Die Verbrauchssensoren eines Vertrags (Zweizaehlertarif: Hoch- und Niedertarif)."""
    liste = [entry_data.get(CONF_VERBRAUCH_SENSOR)]
    if sparte == SPARTE_ELECTRICITY_HT_NT:
        liste.append(entry_data.get(CONF_VERBRAUCH_SENSOR_NT))
    return [s for s in liste if isinstance(s, str) and s]


def zusammenfassen(je_sensor: list[dict[date, float]]) -> tuple[dict[date, float], set[date]]:
    """Werte mehrerer Sensoren je Zeitraum addiert (ein Sensor ohne Wert zaehlt 0), und die Zeitraeume, die nur
    teilweise erfasst sind: der erste Zeitraum jedes Sensors (die Aufzeichnung beginnt mittendrin)."""
    summe: dict[date, float] = {}
    teil: set[date] = set()
    for werte in je_sensor:
        if not werte:
            continue
        teil.add(min(werte))
        for schluessel, menge in werte.items():
            summe[schluessel] = summe.get(schluessel, 0.0) + menge
    return summe, teil


def _start(eintrag: dict[str, Any], tz) -> date | None:
    start = eintrag.get("start")
    if start is None:
        return None
    zeit = datetime.fromtimestamp(float(start), tz) if isinstance(start, (int, float)) else dt_util.as_local(start)
    return zeit.date()


async def _lesen(
    hass: HomeAssistant, ids: list[str], von: date, bis: date, period: str
) -> list[dict[date, float]]:
    """Verbrauch ("change") je Zeitraum und Sensor, in kWh bei Wh/MWh-Zaehlern."""
    from homeassistant.components.recorder import get_instance
    from homeassistant.components.recorder.statistics import statistics_during_period

    from .coordinator import _einheit_faktor

    tz = dt_util.get_default_time_zone()
    start_dt = datetime.combine(von, datetime.min.time()).replace(tzinfo=tz)
    ende_dt = datetime.combine(bis, datetime.min.time()).replace(tzinfo=tz)
    stats = await get_instance(hass).async_add_executor_job(
        lambda: statistics_during_period(
            hass, start_dt, ende_dt, statistic_ids=set(ids), period=period, units={}, types={"change"}
        )
    )
    ergebnis: list[dict[date, float]] = []
    for sensor in ids:
        faktor = await _einheit_faktor(hass, sensor)
        werte: dict[date, float] = {}
        for eintrag in stats.get(sensor, []) or []:
            tag = _start(eintrag, tz)
            menge = eintrag.get("change")
            if tag is None or menge is None:
                continue
            werte[tag] = float(menge) * faktor
        ergebnis.append(werte)
    return ergebnis


async def verlauf(
    hass: HomeAssistant, entry_data: dict[str, Any], data: dict[str, Any], heute: date | None = None
) -> dict[str, Any]:
    """Monatswerte, Tageswerte der laufenden Laufzeit und Restverbrauch je Monat eines Vertrags."""
    heute = heute or dt_util.now().date()
    sparte = data.get("sparte")
    ids = sensoren(entry_data, sparte) if sparte in METERED else []
    ergebnis: dict[str, Any] = {
        "monate": [], "tage": [], "prognose": list(data.get("prognose_monate") or []), "zaehler": bool(ids),
    }
    if not ids:
        return ergebnis
    try:
        naechster_monat = date(heute.year + (heute.month == 12), heute.month % 12 + 1, 1)
        monate, teil = zusammenfassen(
            await _lesen(hass, ids, date(heute.year - JAHRE_ZURUECK, 1, 1), naechster_monat, "month")
        )
        aktuell = date(heute.year, heute.month, 1)
        ergebnis["monate"] = [
            {"monat": f"{m.year:04d}-{m.month:02d}", "verbrauch": round(v, 3), "teil": m in teil or m == aktuell}
            for m, v in sorted(monate.items())
            if v >= 0
        ]
        beginn = data.get("beginn")
        beginn = beginn if isinstance(beginn, date) else None
        if beginn is not None and beginn <= heute:
            ende = data.get("ende") if isinstance(data.get("ende"), date) else None
            bis = min(heute, ende) + timedelta(days=1) if ende is not None else heute + timedelta(days=1)
            tage, _ = zusammenfassen(await _lesen(hass, ids, beginn, bis, "day"))
            ergebnis["tage"] = [
                {"tag": t.isoformat(), "verbrauch": round(v, 3)} for t, v in sorted(tage.items()) if t >= beginn
            ]
    except Exception as err:  # noqa: BLE001 - ohne Statistik zeigt das Panel die Diagramme einfach nicht
        _LOGGER.debug("Tariffy: Verlauf fuer %s nicht lesbar: %s", ids, err)
    return ergebnis
