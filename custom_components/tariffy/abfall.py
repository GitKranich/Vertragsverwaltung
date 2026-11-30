"""Abfall: Behaelter, Leerungen und ihre Kosten in einem Hauskosten-Vertrag "Abfallgebuehren".

Ein Vertrag "Abfallgebuehren" (Sparte Hauskosten) hat seine Jahresgebuehr wie bisher als Pauschale. Dazu kommen
Behaelter (Restmuell, Bio, ...): jede Tonne ist ein Behaelter mit einer Gebuehr je Leerung (mit Preisstaenden ab einem
Datum), optional einer Gebuehr je Sonderleerung, und einem Zaehler-Helfer (`counter`), den Tariffy bei jeder Leerung
erhoeht. Die Leerungen selbst (ein Datum je Leerung) stehen im Behaelter; aus ihnen rechnet Tariffy die Kosten je
Laufzeit und Jahr mit dem Preis, der am Tag der Leerung galt.

Dieses Modul ist reine Logik ohne Home Assistant-Aufrufe: Eingaben pruefen, speichern (ueber die Vertragsdaten),
Termintitel vergleichen, Kosten und Prognose rechnen. Termine holt abfallkalender.py, Nachfragen und Zaehler macht
leerungen.py.
"""

from __future__ import annotations

from datetime import date, time, timedelta
import re
from typing import Any
import uuid

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import (
    ABFALL_ARTEN,
    ABFALL_ZIELE_MAX,
    BEHAELTER_MAX,
    CONF_ABFALL,
    CONF_BEHAELTER,
    CONF_HAUSKOSTENART,
    CONF_SPARTE,
    HAUSKOSTENART_ABFALL,
    LEERUNGEN_MAX,
    SPARTE_HAUSKOSTEN,
)

_ENTITY_ID = re.compile(r"^[a-z0-9_]+\.[a-z0-9_]+$")
_SERVICE = re.compile(r"^[a-z0-9_]+$")
_UHRZEIT = re.compile(r"^([01]?\d|2[0-3]):([0-5]\d)$")
DEFAULT_UHRZEIT = "18:00"
TITEL_MAX = 5
# so viele vergangene Termine braucht es, bevor die eigene Quote (wie oft rausgestellt) die Prognose bestimmt
QUOTE_MIN_TERMINE = 3


class AbfallError(ValueError):
    """Eingabe nicht moeglich; `code` steht fuer die Meldung des Panels."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


# ------------------------------------------------------------------ Grundlagen
def normalisieren(text: Any) -> str:
    """Fuer den Vergleich von Termintiteln: klein, ohne Rand, Umlaute wie "ue" (die AVL schreibt "Restmuellbehaelter ")."""
    text = str(text or "").strip().lower()
    for alt, neu in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
        text = text.replace(alt, neu)
    return re.sub(r"\s+", " ", text)


def passt(titel: str, suchbegriffe: list[str]) -> bool:
    """Gehoert ein Termin mit diesem Titel zu einem Behaelter mit diesen Suchbegriffen?"""
    norm = normalisieren(titel)
    return any(begriff and normalisieren(begriff) in norm for begriff in suchbegriffe)


def moeglich(data: dict[str, Any]) -> bool:
    """Behaelter gibt es in Hauskosten-Vertraegen der Art Abfall (oder mit einer Art, die danach klingt)."""
    if data.get(CONF_SPARTE) != SPARTE_HAUSKOSTEN:
        return False
    if data.get(CONF_BEHAELTER) or data.get(CONF_ABFALL):
        return True
    art = normalisieren(data.get(CONF_HAUSKOSTENART))
    return art == HAUSKOSTENART_ABFALL or any(wort in art for wort in ("abfall", "muell", "waste", "garbage", "trash"))


def _datum(value: Any, code: str = "invalid_datum") -> date:
    try:
        return date.fromisoformat(str(value)[:10])
    except (TypeError, ValueError) as err:
        raise AbfallError(code) from err


def _betrag(value: Any, code: str) -> float | None:
    if value in (None, ""):
        return None
    try:
        zahl = float(str(value).replace(",", "."))
    except ValueError as err:
        raise AbfallError(code) from err
    if zahl < 0 or zahl != zahl or zahl > 100_000:
        raise AbfallError(code)
    return round(zahl, 4)


def einstellungen(data: dict[str, Any]) -> dict[str, Any]:
    raw = data.get(CONF_ABFALL)
    return dict(raw) if isinstance(raw, dict) else {}


def behaelter_liste(data: dict[str, Any]) -> list[dict[str, Any]]:
    return [dict(b) for b in data.get(CONF_BEHAELTER) or [] if isinstance(b, dict) and b.get("id")]


def behaelter(data: dict[str, Any], bid: str) -> dict[str, Any] | None:
    return next((b for b in behaelter_liste(data) if b["id"] == bid), None)


def uhrzeit(data: dict[str, Any]) -> time:
    match = _UHRZEIT.match(str(einstellungen(data).get("uhrzeit") or DEFAULT_UHRZEIT))
    if not match:
        return time(18, 0)
    return time(int(match.group(1)), int(match.group(2)))


def abholtag(data: dict[str, Any], heute: date) -> date:
    """Nach welchem Abholtag die Nachricht heute fragt: morgen (am Vortag) oder heute (am Abholtag)."""
    return heute + timedelta(days=1) if einstellungen(data).get("vortag", True) else heute


def jahresgebuehr(data: dict[str, Any]) -> float | None:
    """Die Jahresgebuehr laut Bescheid (ohne Leerungen); gesetzt, rechnet der Vertrag mit Saldo und Prognose."""
    wert = einstellungen(data).get("jahresgebuehr")
    try:
        return float(wert) if wert not in (None, "") else None
    except (TypeError, ValueError):
        return None


def hat_quelle(data: dict[str, Any]) -> bool:
    abfall = einstellungen(data)
    return bool(abfall.get("url") or abfall.get("kalender"))


# ------------------------------------------------------------------ Einstellungen
def url_pruefen(value: Any) -> str | None:
    url = str(value or "").strip()
    if not url:
        return None
    if url.lower().startswith("webcal://"):
        url = "https://" + url[len("webcal://"):]
    if not re.match(r"^https?://[^\s/]+\S*$", url, re.IGNORECASE) or len(url) > 1500:
        raise AbfallError("invalid_url")
    return url


def save_einstellungen(hass: HomeAssistant, entry: ConfigEntry, values: dict[str, Any]) -> bool:
    """Speichert Quelle, Uhrzeit und Ziele. Gibt zurueck, ob sich die Quelle (URL/Kalender) geaendert hat."""
    data = entry.data
    if not moeglich(data):
        raise AbfallError("not_available")
    alt = einstellungen(data)
    url = url_pruefen(values.get("url"))
    kalender = str(values.get("kalender") or "").strip().lower() or None
    if kalender is not None and (not kalender.startswith("calendar.") or not _ENTITY_ID.match(kalender)):
        raise AbfallError("invalid_kalender")
    if url and kalender:
        raise AbfallError("zwei_quellen")
    zeit = str(values.get("uhrzeit") or DEFAULT_UHRZEIT).strip()
    match = _UHRZEIT.match(zeit)
    if not match:
        raise AbfallError("invalid_uhrzeit")
    zeit = f"{int(match.group(1)):02d}:{match.group(2)}"
    ziele_raw = values.get("ziele") or []
    if isinstance(ziele_raw, str):
        ziele_raw = [z for z in re.split(r"[,\s]+", ziele_raw) if z]
    ziele: list[str] = []
    for ziel in ziele_raw:
        ziel = str(ziel).strip().lower()
        if ziel.startswith("notify."):
            ziel = ziel[len("notify."):]
        if not _SERVICE.match(ziel):
            raise AbfallError("invalid_ziel")
        if ziel not in ziele:
            ziele.append(ziel)
    if len(ziele) > ABFALL_ZIELE_MAX:
        raise AbfallError("too_many")
    gebuehr = _betrag(values.get("jahresgebuehr"), "invalid_jahresgebuehr")
    neu = {
        **alt,
        "url": url,
        "kalender": kalender,
        "uhrzeit": zeit,
        "vortag": bool(values.get("vortag", True)),
        "ziele": ziele,
        "jahresgebuehr": gebuehr,
    }
    neu = {k: v for k, v in neu.items() if v not in (None, "", [])} | {"vortag": neu["vortag"]}
    if "jahresgebuehr" not in values:  # ein aelteres Panel schickt sie nicht mit: dann bleibt sie
        neu.pop("jahresgebuehr", None)
        if alt.get("jahresgebuehr") is not None:
            neu["jahresgebuehr"] = alt["jahresgebuehr"]
    hass.config_entries.async_update_entry(entry, data={**data, CONF_ABFALL: neu})
    return (alt.get("url"), alt.get("kalender")) != (url, kalender)


# ------------------------------------------------------------------ Behaelter
def _preise(raw: Any, code: str) -> dict[str, float]:
    """Preisstaende {ab-datum: betrag}; als Liste [{ab, betrag}] oder als dict."""
    if raw in (None, ""):
        return {}
    if isinstance(raw, dict):
        items = list(raw.items())
    elif isinstance(raw, list):
        items = [(item.get("ab"), item.get("betrag")) for item in raw if isinstance(item, dict)]
    else:
        raise AbfallError(code)
    preise: dict[str, float] = {}
    for ab, betrag in items:
        if ab in (None, "") and betrag in (None, ""):
            continue
        wert = _betrag(betrag, code)
        if wert is None:
            raise AbfallError(code)
        preise[_datum(ab, code).isoformat()] = wert
    if len(preise) > 30:
        raise AbfallError("too_many")
    return dict(sorted(preise.items()))


def _behaelter_werte(values: dict[str, Any], alt: dict[str, Any] | None) -> dict[str, Any]:
    name = str(values.get("name") or "").strip()[:60]
    if not name:
        raise AbfallError("invalid_name")
    art = str(values.get("art") or "other")
    if art not in ABFALL_ARTEN:
        raise AbfallError("invalid_art")
    groesse = _betrag(values.get("groesse"), "invalid_groesse")
    titel_raw = values.get("titel") or []
    if isinstance(titel_raw, str):
        titel_raw = titel_raw.split(";")
    titel = []
    for begriff in titel_raw:
        begriff = str(begriff).strip()[:60]
        if begriff and begriff not in titel:
            titel.append(begriff)
    if len(titel) > TITEL_MAX:
        raise AbfallError("too_many")
    neu: dict[str, Any] = dict(alt or {})
    neu.update({
        "id": (alt or {}).get("id") or uuid.uuid4().hex[:8],
        "name": name,
        "art": art,
        "titel": titel,
        "preise": _preise(values.get("preise"), "invalid_preis"),
        "sonder_preise": _preise(values.get("sonder_preise"), "invalid_preis"),
        "nachfragen": bool(values.get("nachfragen", True)),
    })
    if groesse is not None:
        neu["groesse"] = int(groesse) if float(groesse).is_integer() else groesse
    else:
        neu.pop("groesse", None)
    if "zaehler" in values and str(values.get("zaehler") or "").strip().lower() != (alt or {}).get("zaehler"):
        neu.pop("sensor", None)  # ein anderer Zaehler: der Template-Sensor des alten gehoert nicht mehr dazu
    for key in ("zaehler", "sensor"):
        if key in values:  # nur, wenn das Panel es mitschickt (ein vorhandener Zaehler bleibt sonst erhalten)
            wert = str(values.get(key) or "").strip().lower()
            if wert and not _ENTITY_ID.match(wert):
                raise AbfallError("invalid_zaehler")
            if wert:
                neu[key] = wert
            else:
                neu.pop(key, None)
    if neu.get("zaehler") and not str(neu["zaehler"]).startswith("counter."):
        raise AbfallError("invalid_zaehler")
    neu.setdefault("leerungen", [])
    neu.setdefault("sonder", [])
    return neu


def save_behaelter(hass: HomeAssistant, entry: ConfigEntry, values: dict[str, Any], bid: str | None = None) -> tuple[str, bool]:
    """Legt einen Behaelter an (ohne bid) oder aendert ihn. Gibt (id, neu angelegt) zurueck."""
    data = entry.data
    if not moeglich(data):
        raise AbfallError("not_available")
    liste = behaelter_liste(data)
    if bid is None:
        if len(liste) >= BEHAELTER_MAX:
            raise AbfallError("too_many")
        eintrag = _behaelter_werte(values, None)
        liste.append(eintrag)
    else:
        index = next((i for i, b in enumerate(liste) if b["id"] == bid), None)
        if index is None:
            raise AbfallError("not_found")
        eintrag = _behaelter_werte(values, liste[index])
        liste[index] = eintrag
    hass.config_entries.async_update_entry(entry, data={**data, CONF_BEHAELTER: liste})
    return eintrag["id"], bid is None


def delete_behaelter(hass: HomeAssistant, entry: ConfigEntry, bid: str) -> None:
    """Entfernt den Behaelter aus dem Vertrag (sein Zaehler-Helfer bleibt in Home Assistant)."""
    liste = behaelter_liste(entry.data)
    neu = [b for b in liste if b["id"] != bid]
    if len(neu) == len(liste):
        raise AbfallError("not_found")
    data = dict(entry.data)
    abfall = einstellungen(data)
    offen = {tag: [b for b in ids if b != bid] for tag, ids in (abfall.get("offen") or {}).items()}
    if abfall:
        abfall["offen"] = {tag: ids for tag, ids in offen.items() if ids}
        data[CONF_ABFALL] = abfall
    if neu:
        data[CONF_BEHAELTER] = neu
    else:
        data.pop(CONF_BEHAELTER, None)
    hass.config_entries.async_update_entry(entry, data=data)


def zaehler_zuordnen(hass: HomeAssistant, entry: ConfigEntry, bid: str, zaehler: str, sensor: str | None) -> None:
    liste = behaelter_liste(entry.data)
    for b in liste:
        if b["id"] == bid:
            b["zaehler"] = zaehler
            if sensor:
                b["sensor"] = sensor
            break
    else:
        raise AbfallError("not_found")
    hass.config_entries.async_update_entry(entry, data={**entry.data, CONF_BEHAELTER: liste})


# ------------------------------------------------------------------ Leerungen
def leerung_eintragen(
    data: dict[str, Any], bid: str, tag: date, sonder: bool = False
) -> tuple[dict[str, Any], bool]:
    """Neue Vertragsdaten mit der Leerung. Gibt (Daten, ob neu) zurueck; dieselbe Leerung zaehlt nur einmal."""
    liste = behaelter_liste(data)
    key = "sonder" if sonder else "leerungen"
    for b in liste:
        if b["id"] != bid:
            continue
        tage = [t for t in b.get(key) or [] if isinstance(t, str)]
        if tag.isoformat() in tage:
            return dict(data), False
        tage.append(tag.isoformat())
        tage.sort()
        b[key] = tage[-LEERUNGEN_MAX:]
        break
    else:
        raise AbfallError("not_found")
    return {**data, CONF_BEHAELTER: liste}, True


def leerung_entfernen(data: dict[str, Any], bid: str, tag: date, sonder: bool = False) -> dict[str, Any]:
    liste = behaelter_liste(data)
    key = "sonder" if sonder else "leerungen"
    for b in liste:
        if b["id"] != bid:
            continue
        tage = [t for t in b.get(key) or [] if isinstance(t, str)]
        if tag.isoformat() not in tage:
            raise AbfallError("not_found")
        tage.remove(tag.isoformat())
        b[key] = tage
        break
    else:
        raise AbfallError("not_found")
    return {**data, CONF_BEHAELTER: liste}


def offen_setzen(data: dict[str, Any], tag: date, ids: list[str], heute: date) -> dict[str, Any]:
    """Merkt sich eine gestellte Frage (Abholtag und Behaelter); Fragen aelter als 14 Tage fallen heraus."""
    abfall = einstellungen(data)
    offen = {
        t: list(i) for t, i in (abfall.get("offen") or {}).items()
        if isinstance(i, list) and _alter_ok(t, heute)
    }
    if ids:
        offen[tag.isoformat()] = list(ids)
    else:
        offen.pop(tag.isoformat(), None)
    abfall["offen"] = offen
    return {**data, CONF_ABFALL: abfall}


def _alter_ok(tag: str, heute: date) -> bool:
    try:
        return (heute - date.fromisoformat(tag)).days <= 14
    except ValueError:
        return False


def offen(data: dict[str, Any], heute: date) -> dict[str, list[str]]:
    return {
        t: list(i) for t, i in (einstellungen(data).get("offen") or {}).items()
        if isinstance(i, list) and i and _alter_ok(t, heute)
    }


# ------------------------------------------------------------------ Termine und Kosten
def termine_fuer(behaelter_eintrag: dict[str, Any], termine: list[tuple[date, str]]) -> list[date]:
    """Die Termine eines Behaelters (aus den Terminen des Kalenders, nach seinen Suchbegriffen)."""
    begriffe = behaelter_eintrag.get("titel") or []
    if not begriffe:
        return []
    return sorted({tag for tag, titel in termine if passt(titel, begriffe)})


def behaelter_am(data: dict[str, Any], tag: date, termine: list[tuple[date, str]], nur_nachfragen: bool = True) -> list[dict[str, Any]]:
    """Die Behaelter, die an diesem Tag geleert werden (fuer die Nachfrage nur die mit "Nachfragen")."""
    return [
        b for b in behaelter_liste(data)
        if (b.get("nachfragen", True) or not nur_nachfragen) and tag in termine_fuer(b, termine)
    ]


def preis_am(preise: dict[str, Any] | None, tag: date) -> float | None:
    """Gebuehr am Tag: der letzte Preisstand ab einem Datum bis zu diesem Tag (davor der erste)."""
    if not preise:
        return None
    staende = sorted((str(k), float(v)) for k, v in preise.items() if v is not None)
    if not staende:
        return None
    wert = staende[0][1]
    for ab, betrag in staende:
        if ab <= tag.isoformat():
            wert = betrag
    return wert


def _tage(liste: Any, von: date | None, bis: date) -> list[date]:
    result = []
    for item in liste or []:
        try:
            tag = date.fromisoformat(str(item))
        except ValueError:
            continue
        if (von is None or tag >= von) and tag <= bis:
            result.append(tag)
    return sorted(result)


def kosten(
    data: dict[str, Any],
    termine: list[tuple[date, str]] | None,
    beginn: date | None,
    ende: date | None,
    heute: date,
) -> dict[str, Any]:
    """Leerungen und ihre Kosten je Behaelter: in der laufenden Laufzeit, im Kalenderjahr und als Prognose.

    - bisher: die erfassten Leerungen der Laufzeit, jede mit dem Preis ihres Tages; eine am Vorabend bestaetigte
      Leerung zaehlt sofort (wie ihr Zaehler), nicht erst am Abholtag
    - prognose_laufzeit: die restlichen Termine bis Vertragsende (ohne Ende: ein Jahr ab Beginn) mal der Quote
    - jahr: die naechsten 12 Monate (fuer "Kosten im Jahr")
    Die Quote ist der Anteil der vergangenen Termine (seit Beginn), an denen die Tonne geleert wurde; mit weniger als
    QUOTE_MIN_TERMINE vergangenen Terminen gilt 1 (jeder Termin).
    """
    termine = termine or []
    bis = min(heute, ende) if ende is not None else heute
    erfasst_bis = ende if ende is not None else date.max
    laufzeit_ende = ende if ende is not None else ((beginn + timedelta(days=365)) if beginn else heute + timedelta(days=365))
    ergebnis: list[dict[str, Any]] = []
    summe_bisher = 0.0
    summe_rest = 0.0
    summe_jahr = 0.0
    for b in behaelter_liste(data):
        preise = b.get("preise") or {}
        sonder_preise = b.get("sonder_preise") or {}
        leer = _tage(b.get("leerungen"), beginn, erfasst_bis)
        sonder = _tage(b.get("sonder"), beginn, erfasst_bis)
        erfasst = set(leer)
        kosten_bisher = sum(preis_am(preise, t) or 0.0 for t in leer) + sum(preis_am(sonder_preise, t) or 0.0 for t in sonder)
        eigene = termine_fuer(b, termine)
        vergangen = [t for t in eigene if (beginn is None or t >= beginn) and t <= bis and t < heute]
        if len(vergangen) >= QUOTE_MIN_TERMINE:
            geleert = sum(1 for t in leer if t in set(vergangen))
            quote = min(1.0, geleert / len(vergangen))
        else:
            quote = 1.0
        kommend = [t for t in eigene if t >= heute]
        # schon erfasste Termine (am Vorabend bestaetigt) stecken in "bisher", nicht noch einmal in der Prognose
        offen_kommend = [t for t in kommend if t not in erfasst]
        rest = [t for t in offen_kommend if t <= laufzeit_ende]
        jahr = [t for t in offen_kommend if t < heute + timedelta(days=365)]
        preis_jetzt = preis_am(preise, heute)
        rest_kosten = sum(preis_am(preise, t) or 0.0 for t in rest) * quote
        jahr_kosten = sum(preis_am(preise, t) or 0.0 for t in jahr) * quote
        if not eigene and leer and beginn is not None:
            # ohne Termine (keine Quelle, Suchbegriff passt nicht): aus den bisherigen Leerungen hochrechnen
            tage_bisher = max(1, (bis - beginn).days)
            je_tag = len(leer) / tage_bisher
            rest_kosten = je_tag * max(0, (laufzeit_ende - heute).days) * (preis_jetzt or 0.0)
            jahr_kosten = je_tag * 365 * (preis_jetzt or 0.0)
        heuer = _tage(b.get("leerungen"), date(heute.year, 1, 1), date(heute.year, 12, 31))
        summe_bisher += kosten_bisher
        summe_rest += rest_kosten
        summe_jahr += jahr_kosten
        ergebnis.append({
            "id": b["id"],
            "name": b.get("name"),
            "art": b.get("art"),
            "groesse": b.get("groesse"),
            "titel": b.get("titel") or [],
            "nachfragen": b.get("nachfragen", True),
            "zaehler": b.get("zaehler"),
            "sensor": b.get("sensor"),
            "preis": preis_jetzt,
            "preise": preise,
            "sonder_preise": sonder_preise,
            "sonder_preis": preis_am(sonder_preise, heute),
            "leerungen_bisher": len(leer),
            "sonder_bisher": len(sonder),
            "leerungen_jahr": len(heuer),
            "kosten_bisher": round(kosten_bisher, 2),
            "quote": round(quote, 3),
            "termine_vergangen": len(vergangen),
            "naechste_leerung": kommend[0] if kommend else None,
            "termine_kommend": kommend[:6],
            "prognose_laufzeit": round(kosten_bisher + rest_kosten, 2),
            "kosten_jahr": round(jahr_kosten, 2),
            # die letzten Leerungen fuer die Liste im Panel (neueste zuerst)
            "letzte": [t.isoformat() for t in reversed(_tage(b.get("leerungen"), None, date.max))][:12],
            "letzte_sonder": [t.isoformat() for t in reversed(_tage(b.get("sonder"), None, date.max))][:6],
        })
    return {
        "behaelter": ergebnis,
        "kosten_bisher": round(summe_bisher, 2),
        "kosten_rest": round(summe_rest, 2),
        "kosten_jahr": round(summe_jahr, 2),
    }
