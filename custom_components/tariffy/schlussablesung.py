"""Der zuletzt an den Anbieter gemeldete Zaehlerstand eines Verbrauchsvertrags (Schlussablesung).

Mit diesem Stand rechnet der Anbieter die Schlussrechnung. Tariffy nimmt ihn deshalb
- fuer die voraussichtliche Schlussrechnung der laufenden Laufzeit (Verbrauch, Kosten, Abschlaege, Saldo),
- fuer den Historien-Eintrag beim Wechsel oder Archivieren und
- als Anfangsstand des Folgevertrags (``verbrauch_start_wert``), damit zwischen Schluss- und Anfangsstand keine
  Menge verloren geht oder doppelt zaehlt.

Gespeichert wird je Laufzeit ``{"datum", "zaehlerstand", "zaehlerstand_nt"}`` unter CONF_SCHLUSSABLESUNG. Die Staende
sind rohe Zaehlerstaende in der Einheit des Zaehlersensors (beim Gas also m³). Beim Wechsel geht die Ablesung nicht auf
den Folgevertrag ueber; dort wird sie zum Anfangsstand, mit der Herkunft unter CONF_STARTWERT_QUELLE.
"""

from __future__ import annotations

from datetime import date
import math
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .const import (
    CONF_ARCHIVIERT,
    CONF_BEGINN,
    CONF_ENDE,
    CONF_HISTORIE,
    CONF_SCHLUSSABLESUNG,
    CONF_SPARTE,
    CONF_STARTWERT_QUELLE,
    CONF_VERBRAUCH_SENSOR,
    CONF_VERBRAUCH_SENSOR_NT,
    CONF_VERBRAUCH_START_WERT,
    CONF_VERBRAUCH_START_WERT_NT,
    CONF_ZAEHLERNUMMER,
    METERED_SPARTEN,
    SPARTE_ELECTRICITY_HT_NT,
)
from .werte import f, parse_date

# So weit darf das Ende einer Laufzeit in der Historie vom Beginn des laufenden Vertrags entfernt sein, damit ihr
# Zaehlerstand als dessen Anfangsstand taugt (Lieferende und Lieferbeginn liegen meist einen Tag auseinander).
ANSCHLUSS_TAGE = 7
QUELLE_SCHLUSSABLESUNG = "schlussablesung"


class SchlussFehler(ValueError):
    """Eingabe nicht brauchbar; `code` steht fuer die Meldung des Panels."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def zweizaehler(data: dict[str, Any]) -> bool:
    return data.get(CONF_SPARTE) == SPARTE_ELECTRICITY_HT_NT


def moeglich(data: dict[str, Any]) -> bool:
    """Ein Verbrauchsvertrag mit Zaehler, der nicht archiviert ist."""
    return (
        data.get(CONF_SPARTE) in METERED_SPARTEN
        and bool(data.get(CONF_VERBRAUCH_SENSOR))
        and not data.get(CONF_ARCHIVIERT)
    )


def _stand(value: Any, code: str) -> float | None:
    if value in (None, ""):
        return None
    try:
        zahl = float(value)
    except (TypeError, ValueError) as err:
        raise SchlussFehler(code) from err
    if not math.isfinite(zahl) or zahl < 0:
        raise SchlussFehler(code)
    return zahl


def pruefen(data: dict[str, Any], values: dict[str, Any], heute: date) -> dict[str, Any]:
    """Die Ablesung aus den Eingaben des Panels. Datum zwischen Vertragsbeginn und heute (gemeldet wird ein Stand, der
    schon abgelesen ist; er darf nach dem Vertragsende liegen, wenn er spaet gemeldet wurde)."""
    datum = parse_date(values.get("datum"))
    if datum is None:
        raise SchlussFehler("invalid_datum")
    beginn = parse_date(data.get(CONF_BEGINN))
    if beginn is not None and datum < beginn:
        raise SchlussFehler("schluss_vor_beginn")
    if datum > heute:
        raise SchlussFehler("schluss_zukunft")
    stand = _stand(values.get("zaehlerstand"), "invalid_zaehlerstand")
    if stand is None:
        raise SchlussFehler("invalid_zaehlerstand")
    ablesung: dict[str, Any] = {"datum": datum.isoformat(), "zaehlerstand": stand}
    if zweizaehler(data):
        stand_nt = _stand(values.get("zaehlerstand_nt"), "invalid_zaehlerstand_nt")
        if stand_nt is None:
            raise SchlussFehler("invalid_zaehlerstand_nt")
        ablesung["zaehlerstand_nt"] = stand_nt
    return ablesung


def lesen(data: dict[str, Any]) -> dict[str, Any] | None:
    """Die gespeicherte Ablesung (oder None, wenn keine brauchbare da ist)."""
    roh = data.get(CONF_SCHLUSSABLESUNG)
    if not isinstance(roh, dict):
        return None
    datum = parse_date(roh.get("datum"))
    stand = f(roh.get("zaehlerstand"))
    if datum is None or stand is None:
        return None
    return {"datum": datum, "zaehlerstand": stand, "zaehlerstand_nt": f(roh.get("zaehlerstand_nt"))}


def speichern(hass: HomeAssistant, entry: ConfigEntry, values: dict[str, Any]) -> dict[str, Any]:
    if not moeglich(entry.data):
        raise SchlussFehler("not_available")
    ablesung = pruefen(entry.data, values, dt_util.now().date())
    hass.config_entries.async_update_entry(entry, data={**entry.data, CONF_SCHLUSSABLESUNG: ablesung})
    return ablesung


def loeschen(hass: HomeAssistant, entry: ConfigEntry) -> None:
    if CONF_SCHLUSSABLESUNG not in entry.data:
        raise SchlussFehler("not_found")
    data = dict(entry.data)
    data.pop(CONF_SCHLUSSABLESUNG)
    hass.config_entries.async_update_entry(entry, data=data)


# ------------------------------------------------------------------ Anfangsstand des Folgevertrags
def _quelle(datum: date | str, stand: float, stand_nt: float | None) -> dict[str, Any]:
    quelle: dict[str, Any] = {
        "art": QUELLE_SCHLUSSABLESUNG,
        "datum": datum.isoformat() if isinstance(datum, date) else str(datum),
        "wert": stand,
    }
    if stand_nt is not None:
        quelle["wert_nt"] = stand_nt
    return quelle


def startwert_fuer_folgevertrag(alt: dict[str, Any], neu: dict[str, Any]) -> dict[str, Any]:
    """Felder, die der Folgevertrag aus der Schlussablesung des endenden Vertrags bekommt: der Schlussstand wird sein
    Anfangsstand. Nur am selben Zaehler (gleicher Sensor, keine andere Zaehlernummer); sonst nichts."""
    ablesung = lesen(alt)
    if ablesung is None or alt.get(CONF_SPARTE) not in METERED_SPARTEN:
        return {}
    if not neu.get(CONF_VERBRAUCH_SENSOR) or neu.get(CONF_VERBRAUCH_SENSOR) != alt.get(CONF_VERBRAUCH_SENSOR):
        return {}
    alte_nummer, neue_nummer = alt.get(CONF_ZAEHLERNUMMER), neu.get(CONF_ZAEHLERNUMMER)
    if alte_nummer and neue_nummer and str(alte_nummer).strip() != str(neue_nummer).strip():
        return {}
    felder: dict[str, Any] = {CONF_VERBRAUCH_START_WERT: ablesung["zaehlerstand"]}
    stand_nt = None
    if (
        zweizaehler(neu)
        and ablesung["zaehlerstand_nt"] is not None
        and neu.get(CONF_VERBRAUCH_SENSOR_NT)
        and neu.get(CONF_VERBRAUCH_SENSOR_NT) == alt.get(CONF_VERBRAUCH_SENSOR_NT)
    ):
        stand_nt = ablesung["zaehlerstand_nt"]
        felder[CONF_VERBRAUCH_START_WERT_NT] = stand_nt
    felder[CONF_STARTWERT_QUELLE] = _quelle(ablesung["datum"], ablesung["zaehlerstand"], stand_nt)
    return felder


def startwert_quelle(data: dict[str, Any]) -> dict[str, Any] | None:
    """Woher der Anfangsstand stammt, fuer die Anzeige im Panel. Nur solange er noch der uebernommene Wert ist: wer ihn
    beim Bearbeiten aendert, hat einen eigenen Anfangsstand."""
    quelle = data.get(CONF_STARTWERT_QUELLE)
    if not isinstance(quelle, dict):
        return None
    start = f(data.get(CONF_VERBRAUCH_START_WERT))
    if start is None or f(quelle.get("wert")) != start:
        return None
    if "wert_nt" in quelle and f(quelle.get("wert_nt")) != f(data.get(CONF_VERBRAUCH_START_WERT_NT)):
        return None
    return {"art": quelle.get("art"), "datum": quelle.get("datum")}


def startwert_aus_laufzeit_moeglich(data: dict[str, Any], index: int) -> bool:
    """Taugt der Endstand der Laufzeit `index` als Anfangsstand des laufenden Vertrags? Nur die juengste Laufzeit mit
    Zaehlerstand am Ende, die (fast) nahtlos vor dem Beginn des laufenden Vertrags endet."""
    historie = list(data.get(CONF_HISTORIE) or [])
    if not 0 <= index < len(historie) or not moeglich(data):
        return False
    term = historie[index]
    if not isinstance(term, dict) or f(term.get("zaehlerstand_ende")) is None or term.get("archiviert"):
        return False
    if zweizaehler(data) and data.get(CONF_VERBRAUCH_SENSOR_NT) and f(term.get("zaehlerstand_ende_nt")) is None:
        return False
    ende, beginn = parse_date(term.get(CONF_ENDE)), parse_date(data.get(CONF_BEGINN))
    if ende is None or beginn is None or abs((beginn - ende).days) > ANSCHLUSS_TAGE:
        return False
    juengste = max(
        (i for i, t in enumerate(historie) if isinstance(t, dict) and not t.get("archiviert")),
        key=lambda i: str(historie[i].get(CONF_ENDE) or ""),
    )
    return juengste == index


def startwert_aus_laufzeit(hass: HomeAssistant, entry: ConfigEntry, index: int) -> None:
    """Uebernimmt den Endstand einer Laufzeit der Historie als Anfangsstand des laufenden Vertrags (wenn der Stand erst
    nach dem Wechsel gemeldet und in der Historie nachgetragen wurde)."""
    data = dict(entry.data)
    if not startwert_aus_laufzeit_moeglich(data, index):
        raise SchlussFehler("startwert_nicht_moeglich")
    term = data[CONF_HISTORIE][index]
    stand = f(term.get("zaehlerstand_ende"))
    stand_nt = f(term.get("zaehlerstand_ende_nt")) if zweizaehler(data) and data.get(CONF_VERBRAUCH_SENSOR_NT) else None
    data[CONF_VERBRAUCH_START_WERT] = stand
    if stand_nt is not None:
        data[CONF_VERBRAUCH_START_WERT_NT] = stand_nt
    data[CONF_STARTWERT_QUELLE] = _quelle(str(term.get(CONF_ENDE)), stand, stand_nt)
    hass.config_entries.async_update_entry(entry, data=data)


def anzeige(ablesung: dict[str, Any] | None) -> dict[str, Any] | None:
    if ablesung is None:
        return None
    return {
        "datum": ablesung["datum"].isoformat(),
        "zaehlerstand": ablesung["zaehlerstand"],
        "zaehlerstand_nt": ablesung["zaehlerstand_nt"],
    }
