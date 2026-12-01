"""Dokumente aus Paperless-ngx mit einem Vertrag verknuepfen.

Gespeichert wird nur der Verweis (Verbindung der Integration "Paperless-ngx Insights",
Dokument-ID, Titel, Datum, eigene Bezeichnung, Adresse der Paperless-Oberflaeche). Suche, Vorschau und Download laufen im Panel
direkt ueber die Befehle jener Integration, mit deren eigener Rechtepruefung pro Benutzer.
"""

from __future__ import annotations

from datetime import date
from typing import Any
from urllib.parse import urlsplit

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import (
    CONF_BEGINN,
    CONF_DOKUMENTE,
    CONF_DOKUMENTE_FOLGE,
    CONF_HISTORIE,
    DOKUMENTE_MAX,
    NEXT_PREFIX,
)

ID_MAX = 2_147_483_647
TITEL_MAX = 300
BEZEICHNUNG_MAX = 100
URL_MAX = 300


class DokumentError(ValueError):
    """Eingabe unbrauchbar; `code` steht fuer die Meldung des Panels."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def _text(value: Any, limit: int, code: str, required: bool = False) -> str | None:
    if value in (None, ""):
        if required:
            raise DokumentError(code)
        return None
    if not isinstance(value, str):
        raise DokumentError(code)
    text = " ".join(value.split())
    if (required and not text) or len(text) > limit:
        raise DokumentError(code)
    return text or None


def _eintrag(values: dict[str, Any]) -> dict[str, Any]:
    quelle = _text(values.get("paperless_entry"), 64, "invalid_entry", required=True)
    dokument = values.get("id")
    if isinstance(dokument, float) and dokument.is_integer():
        dokument = int(dokument)
    if isinstance(dokument, bool) or not isinstance(dokument, int) or not 1 <= dokument <= ID_MAX:
        raise DokumentError("invalid_id")
    eintrag: dict[str, Any] = {
        "paperless_entry": quelle,
        "id": dokument,
        "titel": _text(values.get("titel"), TITEL_MAX, "invalid_titel", required=True),
    }
    erstellt = values.get("erstellt")
    if erstellt not in (None, ""):
        try:
            eintrag["erstellt"] = date.fromisoformat(str(erstellt)[:10]).isoformat()
        except ValueError as err:
            raise DokumentError("invalid_erstellt") from err
    if bezeichnung := _text(values.get("bezeichnung"), BEZEICHNUNG_MAX, "invalid_bezeichnung"):
        eintrag["bezeichnung"] = bezeichnung
    # Adresse der Paperless-Oberflaeche (fuer "In Paperless oeffnen"); nur http(s)
    if web_url := _text(values.get("web_url"), URL_MAX, "invalid_web_url"):
        teile = urlsplit(web_url)
        if teile.scheme not in ("http", "https") or not teile.netloc or " " in web_url:
            raise DokumentError("invalid_web_url")
        eintrag["web_url"] = web_url.rstrip("/")
    return eintrag


# Wo ein Verweis liegt: beim laufenden Vertrag, beim geplanten Folgevertrag oder bei einer frueheren Laufzeit
ZIEL_VERTRAG = "vertrag"
ZIEL_FOLGE = "folge"
ZIEL_LAUFZEIT = "laufzeit"
ZIELE = (ZIEL_VERTRAG, ZIEL_FOLGE, ZIEL_LAUFZEIT)
# Schluessel der Verweise im Eintrag einer Laufzeit der Historie
LAUFZEIT_KEY = "dokumente"


def _nur_verweise(items: Any) -> list[dict[str, Any]]:
    return [item for item in items or [] if isinstance(item, dict)]


def liste(data: dict[str, Any], key: str = CONF_DOKUMENTE) -> list[dict[str, Any]]:
    """Die gespeicherten Verweise (fehlerhafte Eintraege werden uebergangen)."""
    return _nur_verweise(data.get(key))


def folge_geplant(entry: ConfigEntry) -> bool:
    """Ist ein Folgevertrag geplant? (Ohne Wechseldatum speichert das Formular keinen Plan.)"""
    return bool((entry.options or {}).get(NEXT_PREFIX + CONF_BEGINN))


def _lesen(entry: ConfigEntry, ziel: str, laufzeit: int | None) -> list[dict[str, Any]]:
    if ziel == ZIEL_FOLGE:
        if not folge_geplant(entry):
            raise DokumentError("no_plan")
        return liste(entry.data, CONF_DOKUMENTE_FOLGE)
    if ziel == ZIEL_LAUFZEIT:
        historie = entry.data.get(CONF_HISTORIE) or []
        if laufzeit is None or not 0 <= laufzeit < len(historie) or not isinstance(historie[laufzeit], dict):
            raise DokumentError("not_found")
        return _nur_verweise(historie[laufzeit].get(LAUFZEIT_KEY))
    if ziel != ZIEL_VERTRAG:
        raise DokumentError("invalid_ziel")
    return liste(entry.data)


def _schreiben(
    hass: HomeAssistant, entry: ConfigEntry, ziel: str, laufzeit: int | None, dokumente: list[dict[str, Any]]
) -> None:
    data = dict(entry.data)
    if ziel == ZIEL_LAUFZEIT:
        historie = list(data.get(CONF_HISTORIE) or [])
        term = {key: value for key, value in historie[laufzeit].items() if key != LAUFZEIT_KEY}
        if dokumente:
            term[LAUFZEIT_KEY] = dokumente
        historie[laufzeit] = term
        data[CONF_HISTORIE] = historie
    else:
        key = CONF_DOKUMENTE_FOLGE if ziel == ZIEL_FOLGE else CONF_DOKUMENTE
        if dokumente:
            data[key] = dokumente
        else:
            data.pop(key, None)
    hass.config_entries.async_update_entry(entry, data=data)


def save_dokument(
    hass: HomeAssistant,
    entry: ConfigEntry,
    values: dict[str, Any],
    index: int | None = None,
    ziel: str = ZIEL_VERTRAG,
    laufzeit: int | None = None,
) -> None:
    """Verknuepft ein Dokument oder ersetzt einen Verweis (index) - beim laufenden Vertrag, beim
    geplanten Folgevertrag oder bei einer frueheren Laufzeit."""
    eintrag = _eintrag(values)
    dokumente = _lesen(entry, ziel, laufzeit)
    if index is not None and not 0 <= index < len(dokumente):
        raise DokumentError("not_found")
    for position, item in enumerate(dokumente):
        if position != index and (item.get("paperless_entry"), item.get("id")) == (
            eintrag["paperless_entry"],
            eintrag["id"],
        ):
            raise DokumentError("duplicate")
    if index is None:
        if len(dokumente) >= DOKUMENTE_MAX:
            raise DokumentError("too_many")
        dokumente.append(eintrag)
    else:
        dokumente[index] = eintrag
    _schreiben(hass, entry, ziel, laufzeit, dokumente)


def delete_dokument(
    hass: HomeAssistant, entry: ConfigEntry, index: int, ziel: str = ZIEL_VERTRAG, laufzeit: int | None = None
) -> None:
    """Entfernt einen Verweis (das Dokument in Paperless bleibt unberuehrt)."""
    dokumente = _lesen(entry, ziel, laufzeit)
    if not 0 <= index < len(dokumente):
        raise DokumentError("not_found")
    del dokumente[index]
    _schreiben(hass, entry, ziel, laufzeit, dokumente)


def payload(items: Any) -> list[dict[str, Any]]:
    """Die Verweise fuer das Panel, nach Datum (neueste zuerst), mit ihrer Position."""
    eintraege = [{**item, "index": position} for position, item in enumerate(_nur_verweise(items))]
    return sorted(eintraege, key=lambda item: str(item.get("erstellt") or ""), reverse=True)


def in_laufzeit(term: dict[str, Any], dokumente: list[dict[str, Any]]) -> dict[str, Any]:
    """Legt die Verweise des endenden Vertrags in den Eintrag seiner Laufzeit (zu denen, die schon dort sind)."""
    if not dokumente:
        return term
    vorhanden = _nur_verweise(term.get(LAUFZEIT_KEY))
    schon = {(item.get("paperless_entry"), item.get("id")) for item in vorhanden}
    neu = [item for item in dokumente if (item.get("paperless_entry"), item.get("id")) not in schon]
    return {**term, LAUFZEIT_KEY: (vorhanden + neu)[: DOKUMENTE_MAX * 2]}
