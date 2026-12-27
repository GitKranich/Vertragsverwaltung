"""Kleine Hilfsfunktionen fuer Werte aus den Vertragsdaten: Zahlen, Datumsangaben, Monate und Einheiten.

Reine Funktionen ohne Home Assistant: sie bekommen Werte und geben Werte zurueck, damit sie sich ohne
laufendes System testen lassen. Der Coordinator (coordinator.py) ruft sie auf.
"""

from __future__ import annotations

import calendar
from datetime import date
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant


def parse_date(value: Any) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(str(value))
    except (ValueError, TypeError):
        return None


def f(value: Any) -> float | None:
    if value in (None, ""):
        return None
    try:
        return float(value)
    except (ValueError, TypeError):
        return None


def wasser_einheit(hass: HomeAssistant, entity_id: str | None) -> str:
    state = hass.states.get(entity_id) if entity_id else None
    unit = state.attributes.get("unit_of_measurement") if state else None
    return str(unit or "").strip().lower().replace("m3", "m³")


def in_einheit(wert: float | None, von: str, nach: str) -> float | None:
    """Rechnet einen Wasserverbrauch von Liter in m³ (oder zurueck) um; sonst unveraendert."""
    if wert is None:
        return None
    if von == "l" and nach == "m³":
        return wert / 1000
    if von == "m³" and nach == "l":
        return wert * 1000
    return wert


def monate_wert(value: Any) -> int:
    """Monate aus einer optionalen Eingabe (leer, 0 oder ungueltig = 0)."""
    zahl = f(value)
    return int(zahl) if zahl is not None and zahl > 0 else 0


def minus_months(d: date, months: int) -> date:
    if not months:
        return d
    index = (d.month - 1) - months
    year = d.year + index // 12
    month = index % 12 + 1
    day = min(d.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def plus_months(d: date, months: int) -> date:
    return minus_months(d, -months)


# Gas: therm, MBtu und kWh haben einen festen Wert in kWh; m³, CCF und ft³ brauchen Brennwert und Zustandszahl.
GAS_KWH_FAKTOR = {
    "therm": 29.3071,  # 1 therm = 29.3071 kWh
    "MBtu": 293.071,  # 1 MBtu = 293.071 kWh
    "kWh": 1.0,
}
_GAS_ENERGIE = {"wh", "kwh", "mwh"}
_GAS_VOLUMEN = {"m³", "m3", "ccf", "ft³", "ft3"}


def gas_kwh_faktor(einheit: str | None, brennwert: float | None, zustandszahl: float | None) -> float | None:
    """Faktor, mit dem ein Gasverbrauch in `einheit` zu kWh wird (None: nicht zu berechnen). Brennwert und Zustandszahl
    gelten nur fuer Volumen, auch wenn sie bei kWh im Vertrag stehen (das Formular belegt sie vor)."""
    if einheit in GAS_KWH_FAKTOR:
        return GAS_KWH_FAKTOR[einheit]
    if brennwert and zustandszahl:
        return brennwert * zustandszahl
    return None


def gas_mess_einheit(vertrag: str | None, zaehler: str | None) -> str | None:
    """Einheit des gemessenen Gasverbrauchs. Nennt der Zaehler eine andere Art als der Vertrag (Volumen statt Energie
    oder umgekehrt), gilt der Zaehler: abgelesen wird oft in m³, abgerechnet in kWh. Sonst gilt der Vertrag.
    Wh und MWh sind vorher schon in kWh umgerechnet."""
    z = str(zaehler or "").strip().lower()
    if z in _GAS_ENERGIE:
        return "kWh"
    if z in _GAS_VOLUMEN and vertrag in GAS_KWH_FAKTOR:
        return str(zaehler).strip()
    return vertrag
