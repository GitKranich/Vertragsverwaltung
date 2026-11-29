"""Kalender eines Vertrags "Abfallgebuehren": die Abholtermine, die Tariffy holt (abfallkalender.py).

Die Termine stehen so im Kalender von Home Assistant und lassen sich in eigenen Automationen und Karten nutzen. Es gibt
den Kalender nur fuer einen Vertrag mit Abfallkalender (Adresse oder Kalender-Entitaet); kommt die Quelle spaeter dazu,
laedt das Panel den Vertrag neu.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import TYPE_CHECKING

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from . import abfall
from .const import DOMAIN
from .coordinator import TariffyCoordinator

if TYPE_CHECKING:
    from . import TariffyConfigEntry


async def async_setup_entry(
    hass: HomeAssistant, entry: "TariffyConfigEntry", async_add_entities: AddEntitiesCallback
) -> None:
    coordinator = entry.runtime_data
    if coordinator.leerungen is not None and abfall.hat_quelle(entry.data):
        async_add_entities([AbfallKalender(coordinator, entry)])


class AbfallKalender(CoordinatorEntity[TariffyCoordinator], CalendarEntity):
    _attr_has_entity_name = True
    _attr_translation_key = "abfallkalender"
    _attr_icon = "mdi:delete-clock"

    def __init__(self, coordinator: TariffyCoordinator, entry: "TariffyConfigEntry") -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_abfallkalender"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, entry.entry_id)}, name=entry.title)

    def _termine(self) -> list[tuple[date, str]]:
        planer = self.coordinator.leerungen
        return planer.termine() if planer is not None else []

    @staticmethod
    def _event(tag: date, titel: str) -> CalendarEvent:
        return CalendarEvent(start=tag, end=tag + timedelta(days=1), summary=titel.strip() or "–")

    @property
    def event(self) -> CalendarEvent | None:
        heute = dt_util.now().date()
        kommend = [(t, s) for t, s in self._termine() if t >= heute]
        return self._event(*kommend[0]) if kommend else None

    async def async_get_events(self, hass: HomeAssistant, start_date: datetime, end_date: datetime) -> list[CalendarEvent]:
        von = dt_util.as_local(start_date).date()
        bis = dt_util.as_local(end_date).date()
        return [self._event(t, s) for t, s in self._termine() if von <= t <= bis]
