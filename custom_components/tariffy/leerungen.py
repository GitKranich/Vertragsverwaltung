"""Leerungen: Abholtermine abrufen, nachfragen, ob die Tonne rausgestellt wurde, und die Zaehler erhoehen.

Je Vertrag "Abfallgebuehren" mit Behaeltern laeuft ein `LeerungsPlaner`:

* Termine: einmal am Tag (nachts, zu einer festen Minute je Vertrag) und beim Einrichten, wenn der letzte Abruf aelter
  als einen Tag ist, holt er die Termine (abfallkalender.py).
* Nachfrage: zur eingestellten Uhrzeit fragt er nach den Behaeltern des Abholtags (am Vortag nach morgen, sonst nach
  heute). Die Nachricht geht an alle eingestellten Ziele, an Geraete der Companion-App (`notify.mobile_app_*`) mit
  Knoepfen. Alle bekommen denselben `tag`: sobald auf einem Geraet geantwortet wird (Knopf, Panel oder Dienst),
  schickt er an alle `clear_notification`, die Nachricht verschwindet ueberall.
* Antwort: je rausgestelltem Behaelter traegt er die Leerung ein (ein Datum je Behaelter und Tag, doppelte Antworten
  zaehlen nicht doppelt) und erhoeht dessen Zaehler-Helfer (`counter.increment`). Unbeantwortete Fragen bleiben 14 Tage
  im Panel unter "Offen".
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
import logging
from typing import TYPE_CHECKING, Any
import zlib

from homeassistant.components import persistent_notification
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers.event import async_track_time_change
from homeassistant.util import dt as dt_util

from . import abfall, abfallkalender
from .const import CONF_BEHAELTER, DOMAIN

if TYPE_CHECKING:
    from .coordinator import TariffyCoordinator

_LOGGER = logging.getLogger(__name__)

ACTION_PREFIX = "TARIFFY_LEERUNG"
EVENT_ACTION = "mobile_app_notification_action"
NOTIFY_ID_PREFIX = "tariffy_leerung_"
NOTIFY_ID_KALENDER_PREFIX = "tariffy_abfallkalender_"
DATA_KEY = f"{DOMAIN}_leerungen"
ALLE = "alle"
KEINE = "keine"

_TEXTE = {
    "de": {
        "titel_morgen": "Leerung morgen",
        "titel_heute": "Leerung heute",
        "frage_morgen": "{namen} {verb} morgen ({tag}) geleert. Rausgestellt?",
        "frage_heute": "{namen} {verb} heute ({tag}) geleert. Rausgestellt?",
        "wird": "wird",
        "werden": "werden",
        "und": "und",
        "nur": "Nur {name}",
        "beide": "Beide ✓",
        "alle": "Alle ✓",
        "keine": "Nicht rausgestellt",
        "keine_kurz": "Keine",
        "auswahl": "Auswahl…",
        "kalender_titel": "Tariffy: Abfallkalender nicht erreichbar",
        "kalender_text": "Die Abholtermine für „{name}“ ließen sich seit {seit} nicht abrufen ({code}). "
        "Tariffy rechnet mit den zuletzt geholten Terminen weiter.",
        "panel_titel": "Leerung: {name}",
    },
    "en": {
        "titel_morgen": "Collection tomorrow",
        "titel_heute": "Collection today",
        "frage_morgen": "{namen} {verb} collected tomorrow ({tag}). Put out?",
        "frage_heute": "{namen} {verb} collected today ({tag}). Put out?",
        "wird": "is",
        "werden": "are",
        "und": "and",
        "nur": "Only {name}",
        "beide": "Both ✓",
        "alle": "All ✓",
        "keine": "Not put out",
        "keine_kurz": "None",
        "auswahl": "Choose…",
        "kalender_titel": "Tariffy: waste calendar not reachable",
        "kalender_text": "The collection dates for \"{name}\" could not be fetched since {seit} ({code}). "
        "Tariffy keeps using the dates fetched last.",
        "panel_titel": "Collection: {name}",
    },
}


def _sprache(hass: HomeAssistant) -> str:
    return "de" if str(hass.config.language or "").lower().startswith("de") else "en"


def _t(hass: HomeAssistant, key: str, **werte: Any) -> str:
    return _TEXTE[_sprache(hass)][key].format(**werte)


def _datum_kurz(hass: HomeAssistant, tag: date) -> str:
    if _sprache(hass) == "de":
        return f"{['Mo', 'Di', 'Mi', 'Do', 'Fr', 'Sa', 'So'][tag.weekday()]}, {tag:%d.%m.}"
    return f"{tag:%a} {tag.isoformat()}"


def _namen(hass: HomeAssistant, namen: list[str]) -> str:
    if len(namen) <= 1:
        return "".join(namen)
    return f"{', '.join(namen[:-1])} {_t(hass, 'und')} {namen[-1]}"


def action_id(entry_id: str, tag: date, auswahl: str) -> str:
    return f"{ACTION_PREFIX}|{entry_id}|{tag.isoformat()}|{auswahl}"


def action_lesen(action: Any) -> tuple[str, date, str] | None:
    teile = str(action or "").split("|")
    if len(teile) != 4 or teile[0] != ACTION_PREFIX:
        return None
    try:
        return teile[1], date.fromisoformat(teile[2]), teile[3]
    except ValueError:
        return None


def benachrichtigungs_tag(entry_id: str, tag: date) -> str:
    return f"tariffy_leerung_{entry_id}_{tag.isoformat()}"


class LeerungsPlaner:
    """Termine, Nachfragen und Zaehler eines Vertrags "Abfallgebuehren"."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, coordinator: "TariffyCoordinator") -> None:
        self.hass = hass
        self.entry = entry
        self.coordinator = coordinator
        self.speicher: abfallkalender.TerminSpeicher | None = None

    # ----------------------------------------------------------------- Einrichten
    async def async_setup(self) -> None:
        self.speicher = await abfallkalender.async_speicher(self.hass)
        entry = self.entry
        # Abruf einmal am Tag, nachts zu einer festen Minute je Vertrag (nicht alle Installationen gleichzeitig)
        minute = zlib.crc32(entry.entry_id.encode()) % 60
        entry.async_on_unload(async_track_time_change(self.hass, self._abruf_zeit, hour=3, minute=minute, second=7))
        zeit = abfall.uhrzeit(entry.data)
        entry.async_on_unload(
            async_track_time_change(self.hass, self._frage_zeit, hour=zeit.hour, minute=zeit.minute, second=0)
        )
        entry.async_on_unload(self.hass.bus.async_listen(EVENT_ACTION, self._knopf))
        if abfall.hat_quelle(entry.data) and self._abruf_faellig():
            self.hass.async_create_background_task(self.async_abrufen(), f"tariffy_abfall_{entry.entry_id}")

    def _abruf_faellig(self) -> bool:
        info = self.speicher.info(self.entry.entry_id) if self.speicher else {}
        abfall_cfg = abfall.einstellungen(self.entry.data)
        quelle = abfall_cfg.get("url") or abfall_cfg.get("kalender")
        if info.get("quelle") != quelle or not info.get("abgerufen"):
            return True
        try:
            return dt_util.now() - datetime.fromisoformat(info["abgerufen"]) > timedelta(hours=20)
        except ValueError:
            return True

    def termine(self) -> list[tuple[date, str]]:
        return self.speicher.termine(self.entry.entry_id) if self.speicher else []

    # ----------------------------------------------------------------- Termine
    async def _abruf_zeit(self, _now: Any) -> None:
        if abfall.hat_quelle(self.entry.data):
            await self.async_abrufen()

    async def async_abrufen(self) -> dict[str, Any]:
        """Holt die Termine jetzt. Gibt Anzahl und Titel zurueck; wirft KalenderFehler (der alte Stand bleibt)."""
        cfg = abfall.einstellungen(self.entry.data)
        url, kalender = cfg.get("url"), cfg.get("kalender")
        assert self.speicher is not None
        entry_id = self.entry.entry_id
        try:
            termine = await abfallkalender.termine_holen(self.hass, url, kalender)
        except abfallkalender.KalenderFehler as err:
            lange = await self.speicher.async_fehler(entry_id, err.code)
            if lange:
                seit = (self.speicher.info(entry_id).get("fehler_seit") or "")[:10]
                persistent_notification.async_create(
                    self.hass,
                    _t(self.hass, "kalender_text", name=self.entry.title, seit=seit, code=err.code),
                    title=_t(self.hass, "kalender_titel"),
                    notification_id=f"{NOTIFY_ID_KALENDER_PREFIX}{entry_id}",
                )
            _LOGGER.info("Tariffy '%s': Abholtermine nicht abgerufen (%s)", self.entry.title, err.code)
            self.coordinator.async_update_listeners()
            raise
        await self.speicher.async_merken(entry_id, url or kalender or "", termine)
        persistent_notification.async_dismiss(self.hass, f"{NOTIFY_ID_KALENDER_PREFIX}{entry_id}")
        await self.coordinator.async_refresh()
        return {"anzahl": len(termine), "titel": abfallkalender.titel_gefunden(termine)}

    # ----------------------------------------------------------------- Nachfrage
    async def _frage_zeit(self, _now: Any) -> None:
        try:
            await self.async_fragen(abfall.abholtag(self.entry.data, dt_util.now().date()))
        except Exception:  # noqa: BLE001 - eine Nachfrage darf den Vertrag nie stoeren
            _LOGGER.exception("Tariffy '%s': Nachfrage zur Leerung fehlgeschlagen", self.entry.title)

    async def async_fragen(self, tag: date, *, erneut: bool = False, test: bool = False) -> list[str]:
        """Fragt nach den Behaeltern dieses Abholtags. Gibt deren ids zurueck (leer: nichts zu fragen).
        Ein Test (`test`) merkt sich den Tag nicht als gefragt: die Nachfrage zur eingestellten Uhrzeit kommt trotzdem."""
        data = self.entry.data
        heute = dt_util.now().date()
        cfg = abfall.einstellungen(data)
        if cfg.get("gefragt") == tag.isoformat() and not erneut:
            return []
        liste = [
            b for b in abfall.behaelter_am(data, tag, self.termine())
            if tag.isoformat() not in (b.get("leerungen") or [])
        ]
        if not liste:
            return []
        ids = [b["id"] for b in liste]
        neu = abfall.offen_setzen(data, tag, ids, heute)
        if not test:
            neu[abfall.CONF_ABFALL]["gefragt"] = tag.isoformat()
        self.hass.config_entries.async_update_entry(self.entry, data=neu)
        await self._senden(tag, liste, heute)
        self.coordinator.async_update_listeners()
        return ids

    def _knoepfe(self, tag: date, liste: list[dict[str, Any]]) -> list[dict[str, str]]:
        eid = self.entry.entry_id
        if len(liste) == 1:
            return [
                {"action": action_id(eid, tag, liste[0]["id"]), "title": f"{liste[0]['name']} ✓"},
                {"action": action_id(eid, tag, KEINE), "title": _t(self.hass, "keine")},
            ]
        if len(liste) == 2:
            return [
                {"action": action_id(eid, tag, ALLE), "title": _t(self.hass, "beide")},
                *({"action": action_id(eid, tag, b["id"]), "title": _t(self.hass, "nur", name=b["name"])} for b in liste),
            ]
        # Android zeigt hoechstens drei Knoepfe: alle, keine, oder im Panel einzeln waehlen
        return [
            {"action": action_id(eid, tag, ALLE), "title": _t(self.hass, "alle")},
            {"action": action_id(eid, tag, KEINE), "title": _t(self.hass, "keine_kurz")},
            {"action": "URI", "title": _t(self.hass, "auswahl"), "uri": "/tariffy"},
        ]

    async def _senden(self, tag: date, liste: list[dict[str, Any]], heute: date) -> None:
        morgen = tag > heute
        titel = _t(self.hass, "titel_morgen" if morgen else "titel_heute")
        name_vertrag = self.coordinator._titel()  # noqa: SLF001 - Objekt vor dem Vertragsnamen wie in allen Meldungen
        if name_vertrag != self.entry.title:
            titel = f"{name_vertrag.split(' · ')[0]} · {titel}"
        text = _t(
            self.hass, "frage_morgen" if morgen else "frage_heute",
            namen=_namen(self.hass, [b["name"] for b in liste]),
            verb=_t(self.hass, "wird" if len(liste) == 1 else "werden"),
            tag=_datum_kurz(self.hass, tag),
        )
        ziele = abfall.einstellungen(self.entry.data).get("ziele") or []
        knoepfe = self._knoepfe(tag, liste)
        gesendet = False
        for ziel in ziele:
            daten: dict[str, Any] = {"title": titel, "message": text}
            if ziel.startswith("mobile_app_"):
                daten["data"] = {
                    "tag": benachrichtigungs_tag(self.entry.entry_id, tag),
                    "group": "tariffy_leerung",
                    "actions": knoepfe,
                    "url": "/tariffy",
                    "clickAction": "/tariffy",
                }
            try:
                await self.hass.services.async_call("notify", ziel, daten, blocking=True)
                gesendet = True
            except Exception as err:  # noqa: BLE001 - ein Geraet, das nicht erreichbar ist, haelt die anderen nicht auf
                _LOGGER.warning("Tariffy: notify.%s nicht erreichbar (%s)", ziel, err)
        if not gesendet:
            # ohne (erreichbares) Ziel: eine Meldung in Home Assistant, beantwortet wird im Panel
            persistent_notification.async_create(
                self.hass, text, title=_t(self.hass, "panel_titel", name=self.entry.title),
                notification_id=f"{NOTIFY_ID_PREFIX}{self.entry.entry_id}",
            )

    async def _wegraeumen(self, tag: date) -> None:
        """Die Frage zu diesem Tag verschwindet auf allen Geraeten (und als Meldung in Home Assistant)."""
        for ziel in abfall.einstellungen(self.entry.data).get("ziele") or []:
            if not ziel.startswith("mobile_app_"):
                continue
            try:
                await self.hass.services.async_call(
                    "notify", ziel,
                    {"message": "clear_notification", "data": {"tag": benachrichtigungs_tag(self.entry.entry_id, tag)}},
                    blocking=True,
                )
            except Exception as err:  # noqa: BLE001
                _LOGGER.debug("Tariffy: notify.%s: Nachricht nicht entfernt (%s)", ziel, err)
        persistent_notification.async_dismiss(self.hass, f"{NOTIFY_ID_PREFIX}{self.entry.entry_id}")

    # ----------------------------------------------------------------- Antworten
    @callback
    def _knopf(self, event: Event) -> None:
        gelesen = action_lesen(event.data.get("action"))
        if gelesen is None or gelesen[0] != self.entry.entry_id:
            return
        _eid, tag, auswahl = gelesen
        self.hass.async_create_task(self.async_antworten(tag, auswahl))

    async def async_antworten(self, tag: date, auswahl: str | list[str]) -> list[str]:
        """Antwort auf die Frage zu `tag`: "alle", "keine", eine Behaelter-id oder eine Liste von ids.
        Gibt die eingetragenen Behaelter zurueck."""
        heute = dt_util.now().date()
        gefragt = abfall.offen(self.entry.data, heute).get(tag.isoformat()) or []
        if isinstance(auswahl, list):
            ids = [bid for bid in auswahl if abfall.behaelter(self.entry.data, bid)]
        elif auswahl == ALLE:
            ids = gefragt or [b["id"] for b in abfall.behaelter_am(self.entry.data, tag, self.termine())]
        elif auswahl == KEINE:
            ids = []
        else:
            ids = [auswahl] if abfall.behaelter(self.entry.data, auswahl) else []
        eingetragen = []
        for bid in ids:
            if await self.async_leerung(bid, tag, refresh=False, offen_pflegen=False):
                eingetragen.append(bid)
        self.hass.config_entries.async_update_entry(
            self.entry, data=abfall.offen_setzen(self.entry.data, tag, [], heute)
        )
        await self._wegraeumen(tag)
        await self.coordinator.async_refresh()
        return eingetragen

    async def async_leerung(
        self, bid: str, tag: date, *, sonder: bool = False, refresh: bool = True, offen_pflegen: bool = True
    ) -> bool:
        """Traegt eine Leerung ein und erhoeht den Zaehler. Gibt zurueck, ob sie neu war. War nach diesem Tag gefragt
        worden, ist der Behaelter damit beantwortet; ist es der letzte, verschwindet die Nachricht ueberall."""
        data, neu = abfall.leerung_eintragen(self.entry.data, bid, tag, sonder)
        if not neu:
            return False
        heute = dt_util.now().date()
        gefragt = abfall.offen(data, heute).get(tag.isoformat()) if (offen_pflegen and not sonder) else None
        rest: list[str] = []
        if gefragt is not None:
            rest = [b for b in gefragt if b != bid]
            data = abfall.offen_setzen(data, tag, rest, heute)
        self.hass.config_entries.async_update_entry(self.entry, data=data)
        await self._zaehlen(bid, "increment")
        if gefragt is not None and not rest:
            await self._wegraeumen(tag)
        if refresh:
            await self.coordinator.async_refresh()
        return True

    async def async_leerungen_nachtragen(self, bid: str, tage: list[date], *, zaehlen: bool = True) -> int:
        """Traegt mehrere Leerungen auf einmal ein (zum Beispiel aus der Leerungsuebersicht des Entsorgers). Mit
        `zaehlen` steigt der Zaehler je neuer Leerung um eins; ohne, wenn er sie schon mitzaehlt. Gibt die Zahl der
        neuen Leerungen zurueck."""
        data = self.entry.data
        neu = 0
        for tag in sorted(set(tage)):
            data, ist_neu = abfall.leerung_eintragen(data, bid, tag)
            neu += int(ist_neu)
        if neu:
            self.hass.config_entries.async_update_entry(self.entry, data=data)
            if zaehlen:
                eintrag = abfall.behaelter(data, bid) or {}
                zaehler = eintrag.get("zaehler")
                state = self.hass.states.get(zaehler) if zaehler else None
                if state is not None:
                    try:
                        stand = int(float(state.state))
                    except ValueError:
                        stand = 0
                    try:
                        await self.hass.services.async_call(
                            "counter", "set_value", {"entity_id": zaehler, "value": stand + neu}, blocking=True
                        )
                    except Exception as err:  # noqa: BLE001 - die Leerungen stehen trotzdem im Vertrag
                        _LOGGER.warning("Tariffy: Zaehler %s nicht geaendert (%s)", zaehler, err)
            await self.coordinator.async_refresh()
        return neu

    async def async_leerung_entfernen(self, bid: str, tag: date, *, sonder: bool = False) -> None:
        self.hass.config_entries.async_update_entry(
            self.entry, data=abfall.leerung_entfernen(self.entry.data, bid, tag, sonder)
        )
        await self._zaehlen(bid, "decrement")
        await self.coordinator.async_refresh()

    async def _zaehlen(self, bid: str, richtung: str) -> None:
        eintrag = abfall.behaelter(self.entry.data, bid) or {}
        zaehler = eintrag.get("zaehler")
        if not zaehler or self.hass.states.get(zaehler) is None:
            return
        try:
            await self.hass.services.async_call("counter", richtung, {"entity_id": zaehler}, blocking=True)
        except Exception as err:  # noqa: BLE001 - die Leerung steht trotzdem im Vertrag
            _LOGGER.warning("Tariffy: Zaehler %s nicht geaendert (%s)", zaehler, err)


# ------------------------------------------------------------------ je Vertrag
async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, coordinator: "TariffyCoordinator") -> None:
    """Startet den Planer fuer einen Vertrag mit Behaeltern oder Abfallkalender (sonst nichts)."""
    if not abfall.moeglich(entry.data) or not (entry.data.get(CONF_BEHAELTER) or abfall.hat_quelle(entry.data)):
        coordinator.leerungen = None
        return
    planer = LeerungsPlaner(hass, entry, coordinator)
    await planer.async_setup()
    coordinator.leerungen = planer


def planer_von(entry: ConfigEntry) -> LeerungsPlaner | None:
    coordinator = getattr(entry, "runtime_data", None)
    return getattr(coordinator, "leerungen", None) if coordinator is not None else None


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    persistent_notification.async_dismiss(hass, f"{NOTIFY_ID_PREFIX}{entry.entry_id}")
    persistent_notification.async_dismiss(hass, f"{NOTIFY_ID_KALENDER_PREFIX}{entry.entry_id}")
    speicher = await abfallkalender.async_speicher(hass)
    await speicher.async_vergessen(entry.entry_id)
