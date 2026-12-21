"""Die Tariffy-Integration."""

from __future__ import annotations

import logging

from homeassistant.components import persistent_notification
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from . import konten, leerungen, objekte
from .backup import async_remember_deleted
from .const import (
    CONF_SPARTE,
    NOTIFY_ID_ABSCHLAG_PREFIX,
    NOTIFY_ID_PREFIX,
    PLATFORMS,
    SPARTEN_MIGRATION,
)
from .coordinator import TariffyCoordinator
from . import services
from .panel import (
    async_attach_entry,
    async_notify,
    async_setup_panel,
    async_unload_panel,
)

_LOGGER = logging.getLogger(__name__)

type TariffyConfigEntry = ConfigEntry[TariffyCoordinator]


async def async_migrate_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Migration alter Config Entries auf neue Version."""
    _LOGGER.debug("Tariffy: Migration von Version %s", entry.version)

    data = dict(entry.data)
    changed = False

    # v1: Sparten-Migration (strom -> electricity, wasser -> water etc.)
    sparte = data.get(CONF_SPARTE, "")
    if sparte in SPARTEN_MIGRATION:
        data[CONF_SPARTE] = SPARTEN_MIGRATION[sparte]
        _LOGGER.info(
            "Tariffy '%s': Sparte migriert '%s' -> '%s'",
            entry.title, sparte, data[CONF_SPARTE],
        )
        changed = True

    if changed:
        hass.config_entries.async_update_entry(entry, data=data)

    return True


async def async_setup_entry(hass: HomeAssistant, entry: TariffyConfigEntry) -> bool:
    """Einen Vertrag (ConfigEntry) einrichten."""
    # jeder Vertrag gehoert fest zu einem Objekt (alte Vertraege kommen hier ins Default-Objekt)
    await objekte.async_setup_entry(hass, entry)
    # die Konten (Uebersicht im Panel) einmal laden, damit das Panel sie sofort zeigen kann
    await konten.async_get(hass)
    coordinator = TariffyCoordinator(hass, entry)
    # Vertrag "Abfallgebuehren" mit Behaeltern: Termine, Nachfragen und Zaehler (vor der ersten Berechnung, die die
    # gespeicherten Termine fuer die Prognose braucht)
    await leerungen.async_setup_entry(hass, entry, coordinator)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    services.async_register(hass)

    # Sidebar panel. Best effort, never fails the setup of the contract.
    await async_setup_panel(hass)
    async_attach_entry(hass, entry, coordinator)
    async_notify(hass)
    return True


async def async_unload_entry(
    hass: HomeAssistant, entry: TariffyConfigEntry
) -> bool:
    """Einen Vertrag entladen."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        await async_unload_panel(hass, entry)
        async_notify(hass)
    return unloaded


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Ein geloeschter Vertrag hinterlaesst keine offenen Meldungen."""
    for prefix in (NOTIFY_ID_PREFIX, NOTIFY_ID_ABSCHLAG_PREFIX):
        persistent_notification.async_dismiss(hass, f"{prefix}{entry.entry_id}")
    await leerungen.async_remove_entry(hass, entry)
    # 30 Tage lang zurueckholbar (Panel > Sicherung); das Loeschen scheitert daran nie
    await async_remember_deleted(hass, entry)
