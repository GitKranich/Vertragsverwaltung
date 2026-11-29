"""Dienste der Tariffy-Integration.

`tariffy.leerung_erfassen`: eine Leerung eines Behaelters eintragen, z. B. aus einer Automation, mit einem NFC-Tag an der
Tonne oder per Sprachbefehl. Der Behaelter wird ueber eine seiner Entitaeten angegeben: den Zaehler-Helfer
(`counter.*`), seinen Template-Sensor oder den Sensor "Naechste Leerung" von Tariffy. Wie eine Antwort auf die Nachfrage:
dieselbe Leerung zaehlt nur einmal, der Zaehler wird erhoeht, eine offene Nachfrage zu diesem Tag ist beantwortet.
"""

from __future__ import annotations

from datetime import date

import voluptuous as vol

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv, entity_registry as er
from homeassistant.util import dt as dt_util

from . import abfall, leerungen
from .const import DOMAIN

SERVICE_LEERUNG = "leerung_erfassen"
ATTR_DATUM = "datum"
ATTR_SONDER = "sonderleerung"

SCHEMA_LEERUNG = vol.Schema(
    {
        vol.Required("entity_id"): cv.entity_id,
        vol.Optional(ATTR_DATUM): cv.date,
        vol.Optional(ATTR_SONDER, default=False): cv.boolean,
    }
)


def _finden(hass: HomeAssistant, entity_id: str) -> tuple[leerungen.LeerungsPlaner, str] | None:
    """Vertrag (sein Planer) und Behaelter zu einer Entitaet."""
    reg = er.async_get(hass).async_get(entity_id)
    for entry in hass.config_entries.async_entries(DOMAIN):
        if entry.state is not ConfigEntryState.LOADED:
            continue
        planer = leerungen.planer_von(entry)
        if planer is None:
            continue
        for b in abfall.behaelter_liste(entry.data):
            if entity_id in (b.get("zaehler"), b.get("sensor")):
                return planer, b["id"]
            if reg is not None and reg.platform == DOMAIN and reg.unique_id == f"{entry.entry_id}_leerung_{b['id']}":
                return planer, b["id"]
    return None


async def _leerung(call: ServiceCall) -> dict[str, object]:
    hass = call.hass
    gefunden = _finden(hass, call.data["entity_id"])
    if gefunden is None:
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="kein_behaelter",
            translation_placeholders={"entity_id": call.data["entity_id"]},
        )
    planer, bid = gefunden
    tag: date = call.data.get(ATTR_DATUM) or dt_util.now().date()
    neu = await planer.async_leerung(bid, tag, sonder=call.data[ATTR_SONDER])
    return {"neu": neu, "datum": tag.isoformat()}


def async_register(hass: HomeAssistant) -> None:
    """Einmal je Home Assistant (bei jedem Vertrag aufgerufen, registriert nur beim ersten)."""
    if hass.services.has_service(DOMAIN, SERVICE_LEERUNG):
        return
    hass.services.async_register(
        DOMAIN, SERVICE_LEERUNG, _leerung, schema=SCHEMA_LEERUNG, supports_response=SupportsResponse.OPTIONAL
    )
