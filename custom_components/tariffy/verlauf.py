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

from .const import (
    CONF_BRENNWERT,
    CONF_HISTORIE,
    CONF_PREISAENDERUNGEN,
    CONF_VERBRAUCH_SENSOR,
    CONF_VERBRAUCH_SENSOR_NT,
    CONF_ZUSTANDSZAHL,
    GAS_SPARTE,
    PREISAENDERUNG_SPARTEN,
    SPARTE_ELECTRICITY_HT_NT,
)
from .preise import preis_segmente

_LOGGER = logging.getLogger(__name__)

JAHRE_ZURUECK = 10  # so weit zurueck liest die Heatmap Monatswerte
WOCHEN = 26  # so viele Wochen zeigt der Kostenueberblick "woechentlich" (Tageswerte so weit zurueck)
MONATE = 36  # so viele Monate zeigt der Kostenueberblick "monatlich"
MONAT_TAGE = 30.44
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


# ------------------------------------------------------------------ Kosten je Kalenderzeitraum
def _f(value: Any) -> float | None:
    try:
        return float(value) if value is not None and value != "" else None
    except (TypeError, ValueError):
        return None


def _tag(value: Any) -> date | None:
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def preisplan(entry_data: dict[str, Any], data: dict[str, Any]) -> list[dict[str, Any]]:
    """Die Preise ueber die Zeit: jede fruehere Laufzeit der Historie mit ihren Preisen und die laufende mit ihren
    Preisaenderungen, als Abschnitte {"von", "bis" (einschliesslich, None = offen), "arbeitspreis", "grundpreis"}.
    Der Grundpreis ist je Monat. Ueberschneiden sich Abschnitte, gilt der spaeter beginnende."""
    plan: list[dict[str, Any]] = []
    for term in entry_data.get(CONF_HISTORIE) or []:
        if not isinstance(term, dict):
            continue
        von, bis = _tag(term.get("beginn")), _tag(term.get("ende"))
        ap = _f(term.get("arbeitspreis"))
        if von is None or bis is None or ap is None:
            continue
        plan.append({"von": von, "bis": bis, "arbeitspreis": ap, "grundpreis": _f(term.get("grundpreis")) or 0.0})
    beginn = _tag(data.get("beginn"))
    if beginn is not None and _f(data.get("arbeitspreis")) is not None:
        ende = _tag(data.get("ende"))
        # Grundpreis mit Niederschlagswasser je Monat, wie der Coordinator rechnet
        extra = (_f(data.get("niederschlag_jahr")) or 0.0) / 12
        segmente = (
            preis_segmente(entry_data, beginn)
            if data.get("sparte") in PREISAENDERUNG_SPARTEN and entry_data.get(CONF_PREISAENDERUNGEN)
            else []
        )
        if len(segmente) > 1:
            for i, seg in enumerate(segmente):
                naechster = segmente[i + 1]["von"] - timedelta(days=1) if i + 1 < len(segmente) else ende
                plan.append({
                    "von": seg["von"], "bis": naechster, "arbeitspreis": seg["arbeitspreis"],
                    "grundpreis": (seg["grundpreis"] or 0.0) + extra,
                })
        else:
            # der Preis, mit dem der Coordinator rechnet (Wasser mit Abwasser, Zweizaehler gemischt)
            ap = _f(data.get("arbeitspreis_gesamt_wasser")) if data.get("sparte") == "water" else None
            plan.append({
                "von": beginn, "bis": ende, "arbeitspreis": ap if ap is not None else _f(data.get("arbeitspreis")),
                "grundpreis": (_f(data.get("grundpreis")) or 0.0) + extra,
            })
    plan = [p for p in plan if p["arbeitspreis"] is not None]
    plan.sort(key=lambda p: p["von"])
    return plan


def _preis_am(plan: list[dict[str, Any]], tag: date) -> dict[str, Any] | None:
    gefunden = None
    for abschnitt in plan:
        if abschnitt["von"] <= tag and (abschnitt["bis"] is None or tag <= abschnitt["bis"]):
            gefunden = abschnitt  # der spaeter beginnende gewinnt
    return gefunden


def _tage(von: date, bis: date):
    tag = von
    while tag <= bis:
        yield tag
        tag += timedelta(days=1)


def _monatsende(monat: date) -> date:
    return date(monat.year + (monat.month == 12), monat.month % 12 + 1, 1) - timedelta(days=1)


def _kosten_gleichmaessig(
    plan: list[dict[str, Any]], von: date, bis: date, menge: float, faktor: float
) -> float | None:
    """Kosten einer Menge, die sich gleichmaessig auf die Tage von `von` bis `bis` verteilt: Arbeitspreis des
    jeweiligen Tages plus Grundpreis je Tag. None, wenn fuer einen Tag kein Preis bekannt ist."""
    tage = list(_tage(von, bis))
    if not tage:
        return None
    summe = 0.0
    for tag in tage:
        preis = _preis_am(plan, tag)
        if preis is None:
            return None
        summe += menge / len(tage) * faktor * preis["arbeitspreis"] + preis["grundpreis"] / MONAT_TAGE
    return summe


def perioden(
    monate: dict[date, float],
    tage: dict[date, float],
    teil: set[date],
    plan: list[dict[str, Any]],
    prognose: list[dict[str, Any]],
    heute: date,
    faktor: float = 1.0,
) -> dict[str, list[dict[str, Any]]]:
    """Verbrauch und Kosten je Kalenderjahr, -monat und -woche (neueste zuerst), fuer den Kostenueberblick.

    Monate und Jahre aus den Monatswerten (innerhalb eines Monats gleichmaessig verteilt, mit dem Preis jedes
    Tages), Wochen aus den Tageswerten. Der laufende Zeitraum zaehlt bis heute und ist `teil`; das laufende Jahr
    bekommt zusaetzlich die Prognose der kommenden Monate der Laufzeit. `kosten` ist None, wo ein Preis fehlt."""
    def eintrag(von: date, bis: date, menge: float | None, kosten: float | None, ist_teil: bool) -> dict[str, Any]:
        return {
            "von": von.isoformat(), "bis": bis.isoformat(),
            "verbrauch": round(menge, 3) if menge is not None else None,
            "kosten": round(kosten, 2) if kosten is not None else None, "teil": ist_teil,
        }

    monat_liste: list[dict[str, Any]] = []
    jahre: dict[int, dict[str, Any]] = {}
    for monat in sorted(monate):
        menge = monate[monat]
        bis = min(_monatsende(monat), heute)
        kosten = _kosten_gleichmaessig(plan, monat, bis, menge, faktor)
        ist_teil = monat in teil or bis < _monatsende(monat)
        monat_liste.append(eintrag(monat, _monatsende(monat), menge, kosten, ist_teil))
        jahr = jahre.setdefault(monat.year, {"menge": 0.0, "kosten": 0.0, "ok": True, "teil": False, "monate": 0})
        jahr["menge"] += menge
        jahr["monate"] += 1
        jahr["teil"] = jahr["teil"] or ist_teil
        if kosten is None:
            jahr["ok"] = False
        else:
            jahr["kosten"] += kosten

    jahr_liste = []
    for jahr, werte in sorted(jahre.items()):
        ist_teil = werte["teil"] or werte["monate"] < 12
        item = eintrag(date(jahr, 1, 1), date(jahr, 12, 31), werte["menge"], werte["kosten"] if werte["ok"] else None, ist_teil)
        if jahr == heute.year:
            # die kommenden Monate der Laufzeit in diesem Jahr, mit der Prognose
            fc_menge, fc_kosten = 0.0, 0.0
            for m in prognose:
                start = _tag(f"{m.get('monat')}-01")
                menge = _f(m.get("verbrauch"))
                if start is None or menge is None or start.year != jahr:
                    continue
                von = max(start, heute + timedelta(days=1))
                bis = _monatsende(start)
                if von > bis:
                    continue
                k = _kosten_gleichmaessig(plan, von, bis, menge, faktor)
                fc_menge += menge
                fc_kosten = None if k is None or fc_kosten is None else fc_kosten + k
            if fc_menge:
                item["prognose_verbrauch"] = round(item["verbrauch"] + fc_menge, 3)
                item["prognose_kosten"] = (
                    round(item["kosten"] + fc_kosten, 2) if item["kosten"] is not None and fc_kosten is not None else None
                )
        jahr_liste.append(item)

    wochen: dict[date, dict[str, Any]] = {}
    erste_woche = heute - timedelta(days=heute.weekday()) - timedelta(weeks=WOCHEN - 1)
    for tag in sorted(tage):
        montag = tag - timedelta(days=tag.weekday())
        if montag < erste_woche:
            continue
        w = wochen.setdefault(montag, {"menge": 0.0, "kosten": 0.0, "ok": True, "tage": 0})
        w["menge"] += tage[tag]
        w["tage"] += 1
        preis = _preis_am(plan, tag)
        if preis is None:
            w["ok"] = False
        else:
            w["kosten"] += tage[tag] * faktor * preis["arbeitspreis"] + preis["grundpreis"] / MONAT_TAGE
    wochen_liste = [
        eintrag(montag, montag + timedelta(days=6), w["menge"], w["kosten"] if w["ok"] else None,
                w["tage"] < 7 or montag + timedelta(days=6) > heute)
        for montag, w in sorted(wochen.items())
    ]
    return {
        "jahr": jahr_liste[::-1],
        "monat": monat_liste[::-1][:MONATE],
        "woche": wochen_liste[::-1],
    }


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
        "perioden": {"jahr": [], "monat": [], "woche": []},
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
        # Tageswerte: seit Beginn der Laufzeit (Verlauf) und mindestens die Wochen des Kostenueberblicks
        wochen_ab = heute - timedelta(days=heute.weekday()) - timedelta(weeks=WOCHEN - 1)
        tage_ab = min(beginn, wochen_ab) if beginn is not None and beginn <= heute else wochen_ab
        tage, _ = zusammenfassen(await _lesen(hass, ids, tage_ab, heute + timedelta(days=1), "day"))
        if beginn is not None and beginn <= heute:
            ende = data.get("ende") if isinstance(data.get("ende"), date) else None
            bis = min(heute, ende) if ende is not None else heute
            ergebnis["tage"] = [
                {"tag": t.isoformat(), "verbrauch": round(v, 3)} for t, v in sorted(tage.items()) if beginn <= t <= bis
            ]
        faktor = 1.0
        if sparte == GAS_SPARTE:
            brennwert, zustandszahl = _f(entry_data.get(CONF_BRENNWERT)), _f(entry_data.get(CONF_ZUSTANDSZAHL))
            faktor = brennwert * zustandszahl if brennwert and zustandszahl else 1.0
        ergebnis["perioden"] = perioden(
            {m: v for m, v in monate.items() if v >= 0}, {t: v for t, v in tage.items() if v >= 0}, teil,
            preisplan(entry_data, data), ergebnis["prognose"], heute, faktor,
        )
    except Exception as err:  # noqa: BLE001 - ohne Statistik zeigt das Panel die Diagramme einfach nicht
        _LOGGER.debug("Tariffy: Verlauf fuer %s nicht lesbar: %s", ids, err)
    return ergebnis
