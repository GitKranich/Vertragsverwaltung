"""Abfallkalender: die Abholtermine eines Vertrags "Abfallgebuehren" holen und zwischenspeichern.

Quelle ist entweder die Adresse eines iCalendar-Abos (ICS, z. B. der Link "URL ANZEIGEN" der AVL Ludwigsburg; ein
`webcal://`-Link wird zu `https://`) oder eine vorhandene Kalender-Entitaet in Home Assistant. Tariffy liest daraus nur
Datum und Titel jedes Termins. Die Termine liegen in `.storage/tariffy.abfall` (je Vertrag): ist die Quelle einmal nicht
erreichbar, gilt der letzte Stand weiter. Vergangene Termine bleiben ein gutes Jahr lang gespeichert, damit sich
ausrechnen laesst, wie oft eine Tonne an ihren Terminen rausgestellt wurde.

Der ICS-Leser ist bewusst klein: entfaltete Zeilen, VEVENT mit DTSTART (Datum oder Datum mit Uhrzeit) und SUMMARY.
Wiederkehrende Termine (RRULE) werden fuer bis zu zwei Jahre ausgerollt, soweit sie FREQ=DAILY/WEEKLY/MONTHLY/YEARLY
mit INTERVAL, COUNT, UNTIL haben; feinere Regeln (BYDAY, ...) nicht. Fuer solche Kalender ist die Quelle "Kalender-
Entitaet" gedacht (Home Assistant rollt sie aus).
"""

from __future__ import annotations

import asyncio
from datetime import date, datetime, timedelta
import logging
import re
from typing import Any

import aiohttp

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

STORE_KEY = f"{DOMAIN}.abfall"
STORE_VERSION = 1
DATA_KEY = f"{DOMAIN}_abfall_termine"
MAX_BYTES = 2_000_000
MAX_TERMINE = 1500
VERGANGENE_TAGE = 400  # so lange bleiben vergangene Termine gespeichert
ZUKUNFT_TAGE = 730  # weiter voraus wird nichts gespeichert (und keine Regel ausgerollt)
FEHLER_MELDEN_TAGE = 3  # so lange darf der Abruf scheitern, bevor eine Meldung kommt
TIMEOUT = 30


class KalenderFehler(ValueError):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


# ------------------------------------------------------------------ ICS lesen
def _zeilen(text: str) -> list[str]:
    """Entfaltete Zeilen (RFC 5545: eine Fortsetzungszeile beginnt mit Leerzeichen oder Tab)."""
    zeilen: list[str] = []
    for roh in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        if roh[:1] in (" ", "\t") and zeilen:
            zeilen[-1] += roh[1:]
        else:
            zeilen.append(roh)
    return zeilen


def _text(wert: str) -> str:
    return (
        wert.replace("\\n", " ").replace("\\N", " ").replace("\\,", ",").replace("\\;", ";").replace("\\\\", "\\").strip()
    )


def _datum(wert: str) -> date | None:
    match = re.match(r"^(\d{4})(\d{2})(\d{2})(?:T(\d{2})(\d{2})(\d{2})?(Z)?)?", wert.strip())
    if not match:
        return None
    try:
        tag = date(int(match.group(1)), int(match.group(2)), int(match.group(3)))
    except ValueError:
        return None
    if match.group(4) and match.group(7):  # UTC: in die Zeitzone von Home Assistant
        moment = datetime(tag.year, tag.month, tag.day, int(match.group(4)), int(match.group(5)), tzinfo=dt_util.UTC)
        return dt_util.as_local(moment).date()
    return tag


def _plus_monate(tag: date, monate: int) -> date | None:
    monat = tag.month - 1 + monate
    jahr = tag.year + monat // 12
    try:
        return date(jahr, monat % 12 + 1, tag.day)
    except ValueError:
        return None  # 31. in einem kurzen Monat: dieser Termin entfaellt (wie in RFC 5545)


def _ausrollen(start: date, regel: str, bis: date) -> list[date]:
    teile = dict(t.split("=", 1) for t in regel.split(";") if "=" in t)
    freq = teile.get("FREQ", "").upper()
    if any(key in teile for key in ("BYDAY", "BYMONTHDAY", "BYMONTH", "BYSETPOS", "BYWEEKNO", "BYYEARDAY")):
        return [start]
    try:
        intervall = max(1, int(teile.get("INTERVAL", "1")))
        anzahl = int(teile["COUNT"]) if "COUNT" in teile else None
    except ValueError:
        return [start]
    until = _datum(teile["UNTIL"]) if "UNTIL" in teile else None
    ende = min(bis, until) if until else bis
    tage: list[date] = []
    n = 0
    while n < 2000:
        if freq == "DAILY":
            tag: date | None = start + timedelta(days=n * intervall)
        elif freq == "WEEKLY":
            tag = start + timedelta(weeks=n * intervall)
        elif freq == "MONTHLY":
            tag = _plus_monate(start, n * intervall)
        elif freq == "YEARLY":
            tag = _plus_monate(start, 12 * n * intervall)
        else:
            return [start]
        n += 1
        if tag is None:
            continue
        if tag > ende or (anzahl is not None and len(tage) >= anzahl):
            break
        tage.append(tag)
    return tage


def ics_lesen(text: str, heute: date | None = None) -> list[tuple[date, str]]:
    """Alle Termine (Datum, Titel) einer iCalendar-Datei, sortiert. Wirft KalenderFehler, wenn es keine ist."""
    if "BEGIN:VCALENDAR" not in text.upper():
        raise KalenderFehler("kein_kalender")
    heute = heute or dt_util.now().date()
    bis = heute + timedelta(days=ZUKUNFT_TAGE)
    termine: set[tuple[date, str]] = set()
    event: dict[str, str] | None = None
    ausnahmen: list[date] = []
    for zeile in _zeilen(text):
        oben = zeile.upper()
        if oben.startswith("BEGIN:VEVENT"):
            event, ausnahmen = {}, []
            continue
        if oben.startswith("END:VEVENT"):
            if event is not None and event.get("DTSTART"):
                start = _datum(event["DTSTART"])
                titel = _text(event.get("SUMMARY", ""))
                status = event.get("STATUS", "").upper()
                if start is not None and status != "CANCELLED":
                    tage = _ausrollen(start, event["RRULE"], bis) if event.get("RRULE") else [start]
                    for tag in tage:
                        if tag not in ausnahmen:
                            termine.add((tag, titel))
            event = None
            continue
        if event is None or ":" not in zeile:
            continue
        kopf, wert = zeile.split(":", 1)
        name = kopf.split(";", 1)[0].upper()
        if name == "EXDATE":
            ausnahmen.extend(t for t in (_datum(w) for w in wert.split(",")) if t is not None)
        elif name in ("DTSTART", "SUMMARY", "RRULE", "STATUS") and name not in event:
            event[name] = wert
        if len(termine) > MAX_TERMINE * 2:
            break
    return sorted(termine)


# ------------------------------------------------------------------ Abruf
async def _url_holen(hass: HomeAssistant, url: str) -> str:
    session = async_get_clientsession(hass)
    try:
        async with asyncio.timeout(TIMEOUT):
            async with session.get(url, headers={"Accept": "text/calendar, */*"}) as response:
                if response.status != 200:
                    raise KalenderFehler(f"http_{response.status}" if response.status in (403, 404) else "http")
                # bis zum Ende lesen: content.read(n) liefert nur, was gerade da ist (beim AVL-Kalender nur den
                # Anfang der Datei, also nur Restmuell und Glas)
                roh = bytearray()
                async for teil in response.content.iter_chunked(65536):
                    roh.extend(teil)
                    if len(roh) > MAX_BYTES:
                        raise KalenderFehler("zu_gross")
    except KalenderFehler:
        raise
    except (aiohttp.ClientError, TimeoutError, asyncio.TimeoutError) as err:
        _LOGGER.debug("Tariffy: Abfallkalender nicht erreichbar: %s", err)
        raise KalenderFehler("nicht_erreichbar") from err
    return bytes(roh).decode("utf-8", errors="replace")


async def _entitaet_holen(hass: HomeAssistant, entity_id: str, heute: date) -> list[tuple[date, str]]:
    if hass.states.get(entity_id) is None:
        raise KalenderFehler("kalender_fehlt")
    tz = dt_util.get_default_time_zone()
    start = datetime.combine(heute - timedelta(days=1), datetime.min.time()).replace(tzinfo=tz)
    ende = datetime.combine(heute + timedelta(days=400), datetime.min.time()).replace(tzinfo=tz)
    try:
        antwort = await hass.services.async_call(
            "calendar", "get_events",
            {"entity_id": entity_id, "start_date_time": start.isoformat(), "end_date_time": ende.isoformat()},
            blocking=True, return_response=True,
        )
    except Exception as err:  # noqa: BLE001 - jeder Fehler des Kalenders heisst: diesmal keine Termine
        raise KalenderFehler("kalender_fehler") from err
    termine: list[tuple[date, str]] = []
    for event in ((antwort or {}).get(entity_id) or {}).get("events") or []:
        start_wert = str(event.get("start") or "")
        try:
            tag = (
                dt_util.as_local(datetime.fromisoformat(start_wert)).date()
                if "T" in start_wert else date.fromisoformat(start_wert[:10])
            )
        except ValueError:
            continue
        termine.append((tag, str(event.get("summary") or "").strip()))
    return sorted(set(termine))


async def termine_holen(hass: HomeAssistant, url: str | None, kalender: str | None) -> list[tuple[date, str]]:
    heute = dt_util.now().date()
    if url:
        return ics_lesen(await _url_holen(hass, url), heute)
    if kalender:
        return await _entitaet_holen(hass, kalender, heute)
    raise KalenderFehler("keine_quelle")


# ------------------------------------------------------------------ Zwischenspeicher
class TerminSpeicher:
    """Die gespeicherten Termine aller Vertraege (ein Store fuer alle)."""

    def __init__(self, hass: HomeAssistant) -> None:
        self._store: Store[dict[str, Any]] = Store(hass, STORE_VERSION, STORE_KEY)
        self.daten: dict[str, dict[str, Any]] = {}

    async def async_load(self) -> None:
        raw = await self._store.async_load()
        self.daten = raw if isinstance(raw, dict) else {}

    def termine(self, entry_id: str) -> list[tuple[date, str]]:
        result = []
        for item in (self.daten.get(entry_id) or {}).get("termine") or []:
            try:
                result.append((date.fromisoformat(item[0]), str(item[1])))
            except (ValueError, IndexError, TypeError):
                continue
        return result

    def info(self, entry_id: str) -> dict[str, Any]:
        eintrag = self.daten.get(entry_id) or {}
        return {k: eintrag.get(k) for k in ("abgerufen", "fehler", "fehler_seit", "quelle")}

    async def async_merken(self, entry_id: str, quelle: str, neu: list[tuple[date, str]]) -> None:
        """Neue Termine uebernehmen: vergangene bleiben (VERGANGENE_TAGE), kommende ersetzt die Quelle."""
        heute = dt_util.now().date()
        alt = self.termine(entry_id) if (self.daten.get(entry_id) or {}).get("quelle") == quelle else []
        behalten = {(t, s) for t, s in alt if (heute - timedelta(days=VERGANGENE_TAGE)) <= t < heute}
        kommend = {(t, s) for t, s in neu if heute - timedelta(days=VERGANGENE_TAGE) <= t <= heute + timedelta(days=ZUKUNFT_TAGE)}
        alle = sorted(behalten | kommend)[-MAX_TERMINE:]
        self.daten[entry_id] = {
            "quelle": quelle,
            "abgerufen": dt_util.now().isoformat(timespec="seconds"),
            "termine": [[t.isoformat(), s] for t, s in alle],
            "fehler": None,
            "fehler_seit": None,
        }
        await self._store.async_save(self.daten)

    async def async_fehler(self, entry_id: str, code: str) -> bool:
        """Merkt sich einen gescheiterten Abruf; gibt zurueck, ob er schon FEHLER_MELDEN_TAGE dauert."""
        eintrag = dict(self.daten.get(entry_id) or {})
        jetzt = dt_util.now()
        seit = eintrag.get("fehler_seit") or jetzt.isoformat(timespec="seconds")
        eintrag.update({"fehler": code, "fehler_seit": seit})
        self.daten[entry_id] = eintrag
        await self._store.async_save(self.daten)
        try:
            return (jetzt - datetime.fromisoformat(seit)).days >= FEHLER_MELDEN_TAGE
        except ValueError:
            return False

    async def async_vergessen(self, entry_id: str) -> None:
        if self.daten.pop(entry_id, None) is not None:
            await self._store.async_save(self.daten)


async def async_speicher(hass: HomeAssistant) -> TerminSpeicher:
    speicher = hass.data.get(DATA_KEY)
    if speicher is None:
        speicher = TerminSpeicher(hass)
        await speicher.async_load()
        hass.data[DATA_KEY] = speicher
    return speicher


def speicher_cached(hass: HomeAssistant) -> TerminSpeicher | None:
    return hass.data.get(DATA_KEY)


def titel_gefunden(termine: list[tuple[date, str]]) -> list[dict[str, Any]]:
    """Die verschiedenen Titel in den Terminen (ohne Rand-Leerzeichen) mit Anzahl und naechstem Termin."""
    heute = dt_util.now().date()
    titel: dict[str, dict[str, Any]] = {}
    for tag, roh in termine:
        name = re.sub(r"\s+", " ", roh).strip()
        if not name:
            continue
        eintrag = titel.setdefault(name, {"titel": name, "anzahl": 0, "naechster": None})
        if tag >= heute:
            eintrag["anzahl"] += 1
            if eintrag["naechster"] is None or tag < eintrag["naechster"]:
                eintrag["naechster"] = tag
    return sorted(titel.values(), key=lambda e: e["titel"].lower())
