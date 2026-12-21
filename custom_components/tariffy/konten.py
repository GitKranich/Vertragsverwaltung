"""Konten: eine Uebersicht der Bankkonten, Karten und Depots mit ihren Stammdaten (nur zur Dokumentation).

Die Konten stehen in einem eigenen Speicher (`.storage/tariffy.konten`), getrennt von den Vertraegen: Sie haben keine
Entitaeten und keine Berechnung. Jedes Konto gehoert wie ein Vertrag zu genau einem Objekt.

Bewusst gibt es **kein Feld fuer Passwoerter, PINs oder TANs**: Home Assistant legt seine Daten unverschluesselt in
`.storage` ab, und sie landen in jeder Sicherung. Gespeichert werden nur der Benutzername und ein Hinweis, wo die
Zugangsdaten liegen (zum Beispiel der Eintrag im Passwortmanager).

Alles hier enthaelt persoenliche Daten: Das Panel bekommt die Konten nur fuer Administratoren, die Befehle zum Aendern
verlangen einen Administrator, und die Diagnose eines Vertrags enthaelt sie nicht.
"""

from __future__ import annotations

import asyncio
import logging
import re
from typing import Any
from urllib.parse import urlsplit
import uuid

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.storage import Store

from . import objekte as objekte_mod
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

STORE_VERSION = 1
STORE_KEY = f"{DOMAIN}.konten"
DATA_KEY = f"{DOMAIN}_konten"
LOCK_KEY = f"{DOMAIN}_konten_lock"
MAX_KONTEN = 200

KONTOARTEN = (
    "giro",
    "tagesgeld",
    "festgeld",
    "sparkonto",
    "kreditkarte",
    "depot",
    "darlehen",
    "bausparen",
    "paypal",
    "sonstiges",
)
DEFAULT_KONTOART = "giro"

# Freie Textfelder und ihre Hoechstlaenge (Zeichen). Mehrzeilig sind nur die Notiz und die Adresse.
TEXTFELDER = {
    "bank": 80,
    "inhaber": 120,
    "kontonummer": 34,
    "blz": 12,
    "kundennummer": 60,
    "benutzername": 100,
    "zugang_hinweis": 200,
    "telefon": 50,
    "waehrung": 3,
    "notiz": 1000,
}
MEHRZEILIG = frozenset({"notiz"})
MAX_NAME = 80
MAX_URL = 500
# Alle Felder eines Kontos (ausser id), in dieser Reihenfolge gespeichert
FELDER = ("name", "objekt_id", "kontoart", "icon", "iban", "bic", "online_banking", *TEXTFELDER)

# Woerter, die auf ein Passwort in einem Feld hindeuten: solche Eingaben werden abgelehnt (der Hinweis soll sagen,
# WO die Zugangsdaten liegen, nicht welche es sind).
_GEHEIM = re.compile(r"\b(passwor[dt]|kennwort|pin|tan)\s*[:=]", re.IGNORECASE)
_BIC = re.compile(r"^[A-Z]{4}[A-Z]{2}[A-Z0-9]{2}([A-Z0-9]{3})?$")
_WAEHRUNG = re.compile(r"^[A-Z]{3}$")


class KontoError(ValueError):
    """Konto-Aenderung nicht moeglich; `code` steht fuer die Meldung des Panels."""

    def __init__(self, code: str, feld: str | None = None) -> None:
        super().__init__(code)
        self.code = code
        self.feld = feld


# ------------------------------------------------------------ Pruefung
def iban_normalisieren(value: Any) -> str:
    """Die IBAN ohne Leerzeichen und in Grossbuchstaben ("" wenn leer)."""
    return re.sub(r"[\s-]", "", str(value or "")).upper()


def iban_ok(iban: str) -> bool:
    """Laenderkennung, Pruefziffern, 15 bis 34 Zeichen und die Pruefsumme modulo 97 (ISO 13616)."""
    if not re.fullmatch(r"[A-Z]{2}\d{2}[A-Z0-9]{11,30}", iban):
        return False
    umgestellt = iban[4:] + iban[:4]
    ziffern = "".join(str(int(ch, 36)) for ch in umgestellt)
    return int(ziffern) % 97 == 1


def iban_maskiert(iban: str) -> str:
    """Die IBAN mit sichtbarer Laenderkennung und den letzten vier Zeichen (fuer Listen und Meldungen)."""
    if len(iban) < 8:
        return iban
    return f"{iban[:4]} •••• {iban[-4:]}"


def url_ok(value: str) -> bool:
    """Nur ein https-Link mit Rechnernamen, ohne Leerzeichen (kein javascript:, data:, http:)."""
    if not value or len(value) > MAX_URL or re.search(r"\s", value):
        return False
    try:
        teile = urlsplit(value)
    except ValueError:
        return False
    return teile.scheme == "https" and bool(teile.hostname)


def _text(value: Any, feld: str, grenze: int, mehrzeilig: bool = False) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise KontoError("invalid_value", feld)
    text = value.strip() if mehrzeilig else " ".join(value.split())
    if not text:
        return None
    if len(text) > grenze:
        raise KontoError("too_long", feld)
    if _GEHEIM.search(text):
        raise KontoError("secret", feld)
    return text


def _icon(value: Any) -> str | None:
    text = str(value or "").strip()
    if not text:
        return None
    if len(text) > 64 or not re.fullmatch(r"[a-z0-9_-]+:[a-z0-9_-]+", text, re.IGNORECASE):
        raise KontoError("invalid_icon", "icon")
    return text


def pruefen(values: dict[str, Any], objekte: objekte_mod.Objekte | None) -> dict[str, Any]:
    """Prueft die Eingaben eines Kontos und gibt sie bereinigt zurueck (leere Felder fehlen). Wirft KontoError."""
    konto: dict[str, Any] = {}
    name = " ".join(str(values.get("name") or "").split())
    if not name or len(name) > MAX_NAME:
        raise KontoError("invalid_name", "name")
    if _GEHEIM.search(name):
        raise KontoError("secret", "name")
    konto["name"] = name

    objekt_id = values.get("objekt_id")
    if objekte is not None:
        if objekt_id in (None, ""):
            objekt_id = objekte.vorauswahl
        elif objekte.get(objekt_id) is None:
            raise KontoError("invalid_objekt", "objekt_id")
    if isinstance(objekt_id, str) and objekt_id:
        konto["objekt_id"] = objekt_id

    kontoart = values.get("kontoart") or DEFAULT_KONTOART
    if kontoart not in KONTOARTEN:
        raise KontoError("invalid_kontoart", "kontoart")
    konto["kontoart"] = kontoart

    if icon := _icon(values.get("icon")):
        konto["icon"] = icon

    if iban := iban_normalisieren(values.get("iban")):
        if not iban_ok(iban):
            raise KontoError("invalid_iban", "iban")
        konto["iban"] = iban

    if bic := re.sub(r"\s", "", str(values.get("bic") or "")).upper():
        if not _BIC.match(bic):
            raise KontoError("invalid_bic", "bic")
        konto["bic"] = bic

    if url := str(values.get("online_banking") or "").strip():
        if not url_ok(url):
            raise KontoError("invalid_url", "online_banking")
        konto["online_banking"] = url

    for feld, grenze in TEXTFELDER.items():
        if wert := _text(values.get(feld), feld, grenze, feld in MEHRZEILIG):
            konto[feld] = wert
    if "waehrung" in konto:
        konto["waehrung"] = konto["waehrung"].upper()
        if not _WAEHRUNG.match(konto["waehrung"]):
            raise KontoError("invalid_waehrung", "waehrung")
    return konto


# ------------------------------------------------------------ Speicher
class Konten:
    """Die Konten (im Speicher gehalten, bei jeder Aenderung gesichert)."""

    def __init__(self, hass: HomeAssistant, store: Store, items: list[dict[str, Any]]) -> None:
        self.hass = hass
        self._store = store
        self.items = items

    def get(self, konto_id: Any) -> dict[str, Any] | None:
        return next((item for item in self.items if item["id"] == konto_id), None)

    def von_objekt(self, objekt_id: str) -> list[dict[str, Any]]:
        return [item for item in self.items if item.get("objekt_id") == objekt_id]

    def payload(self) -> list[dict[str, Any]]:
        return [dict(item) for item in self.items]

    async def _save(self) -> None:
        await self._store.async_save({"konten": self.items})

    async def async_save_konto(self, konto_id: str | None, values: dict[str, Any]) -> str:
        """Legt ein Konto an (ohne Id) oder ersetzt die Angaben eines vorhandenen."""
        konto = pruefen(values, objekte_mod.cached(self.hass))
        if konto_id is None:
            if len(self.items) >= MAX_KONTEN:
                raise KontoError("too_many")
            konto_id = uuid.uuid4().hex
            self.items.append({"id": konto_id, **konto})
        else:
            index = next((i for i, item in enumerate(self.items) if item["id"] == konto_id), None)
            if index is None:
                raise KontoError("not_found")
            self.items[index] = {"id": konto_id, **konto}
        await self._save()
        return konto_id

    async def async_delete(self, konto_id: str) -> None:
        if self.get(konto_id) is None:
            raise KontoError("not_found")
        self.items = [item for item in self.items if item["id"] != konto_id]
        await self._save()

    async def async_umziehen(self, objekt_id: str, ziel: str) -> int:
        """Die Konten eines Objekts ziehen in ein anderes um (vor dem Loeschen des Objekts)."""
        betroffen = self.von_objekt(objekt_id)
        for item in betroffen:
            item["objekt_id"] = ziel
        if betroffen:
            await self._save()
        return len(betroffen)

    def vorschau(self, raw: Any) -> list[str]:
        """Die Namen der Konten einer Sicherung, die das Wiederherstellen anlegen wuerde (legt nichts an).

        Vor dem Anlegen der Objekte laesst sich das Objekt nicht sicher bestimmen: ein Konto gilt hier als vorhanden,
        wenn es die Id oder seinen Namen schon gibt."""
        namen: list[str] = []
        if not isinstance(raw, list):
            return namen
        vorhanden = {k["name"].casefold() for k in self.items}
        for item in raw[:MAX_KONTEN]:
            if not isinstance(item, dict):
                continue
            try:
                konto = pruefen({**item, "objekt_id": None}, None)
            except KontoError:
                continue
            if (isinstance(item.get("id"), str) and self.get(item["id"])) or konto["name"].casefold() in vorhanden:
                continue
            vorhanden.add(konto["name"].casefold())
            namen.append(konto["name"])
        return namen

    async def async_restore(self, raw: Any, mapping: dict[str, str]) -> list[str]:
        """Konten aus einer Sicherung: fehlende anlegen (gleiche Id, oder gleicher Name im gleichen Objekt, gilt als
        vorhanden). Gibt die Namen der angelegten Konten zurueck."""
        angelegt: list[str] = []
        if not isinstance(raw, list):
            return angelegt
        objekte = objekte_mod.cached(self.hass)
        for item in raw[:MAX_KONTEN]:
            if not isinstance(item, dict):
                continue
            values = dict(item)
            objekt = mapping.get(values.get("objekt_id"), values.get("objekt_id"))
            values["objekt_id"] = objekt if objekte is None or objekte.get(objekt) else None
            try:
                konto = pruefen(values, objekte)
            except KontoError:
                _LOGGER.warning("Tariffy: unbrauchbares Konto in der Sicherung uebersprungen")
                continue
            konto_id = item.get("id") if isinstance(item.get("id"), str) and 0 < len(item["id"]) <= 64 else None
            if konto_id and self.get(konto_id):
                continue
            if any(
                k["name"].casefold() == konto["name"].casefold() and k.get("objekt_id") == konto.get("objekt_id")
                for k in self.items
            ):
                continue
            if len(self.items) >= MAX_KONTEN:
                break
            self.items.append({"id": konto_id or uuid.uuid4().hex, **konto})
            angelegt.append(konto["name"])
        if angelegt:
            await self._save()
        return angelegt


@callback
def cached(hass: HomeAssistant) -> Konten | None:
    """Die Konten, wenn sie schon geladen sind (fuer synchronen Code)."""
    return hass.data.get(DATA_KEY)


def _gespeichert(raw: Any) -> dict[str, Any] | None:
    """Ein Konto aus dem eigenen Speicher; Unbrauchbares wird uebersprungen (nie still veraendert gespeichert)."""
    if not isinstance(raw, dict) or not isinstance(raw.get("id"), str) or not raw["id"]:
        return None
    try:
        return {"id": raw["id"], **pruefen(raw, None)}
    except KontoError:
        return None


async def async_get(hass: HomeAssistant) -> Konten:
    """Laedt die Konten einmal."""
    if (konten := hass.data.get(DATA_KEY)) is not None:
        return konten
    lock = hass.data.setdefault(LOCK_KEY, asyncio.Lock())
    async with lock:
        if (konten := hass.data.get(DATA_KEY)) is not None:
            return konten
        store: Store = Store(hass, STORE_VERSION, STORE_KEY)
        stored = await store.async_load() or {}
        items = []
        for raw in stored.get("konten") or []:
            konto = _gespeichert(raw)
            if konto is None:
                _LOGGER.warning("Tariffy: unbrauchbares Konto im Speicher uebersprungen")
                continue
            items.append(konto)
        # ein Konto ohne (oder mit geloeschtem) Objekt zeigt das Panel im Default-Objekt
        objekte = await objekte_mod.async_get(hass)
        for konto in items:
            if objekte.get(konto.get("objekt_id")) is None:
                konto["objekt_id"] = objekte.default
        konten = Konten(hass, store, items)
        hass.data[DATA_KEY] = konten
        return konten
