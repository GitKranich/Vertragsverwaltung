"""Coordinator: Berechnung, Tarifwechsel und Kündigungs-Erinnerung."""

from __future__ import annotations

from collections.abc import Callable
from datetime import date, datetime, timedelta
import logging
from typing import TYPE_CHECKING, Any

from homeassistant.const import EVENT_HOMEASSISTANT_STARTED
from homeassistant.core import HomeAssistant
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from . import abfall as abfall_mod, abfallkalender, dokumente as dokumente_mod, loan, schlussablesung as schluss_mod
from .objekte import cached as objekte_cache
from .const import (
    BASIS_FELDER,
    CONF_ABFALL,
    CONF_BEHAELTER,
    CONF_EFFEKTIVZINS,
    CONF_KREDIT_SUMME,
    CONF_LAUFZEIT_MONATE,
    CONF_SOLLZINS,
    SPARTE_LOAN,
    CONF_ABSCHLAG,
    CONF_ABSCHLAG_AB_DATUM,
    CONF_ABSCHLAG_VORHERIGER_WERT,
    CONF_ABSCHLAG_WARNUNG,
    CONF_ABSCHLAG_WARNUNG_BESTAETIGT,
    CONF_ABSCHLAG_WARNUNG_NOTIFY_GESENDET,
    CONF_ABSCHLAG_WARNUNG_SCHWELLE,
    DEFAULT_ABSCHLAG_WARNUNG_SCHWELLE,
    DEFAULT_ZAHLWEISE,
    HISTORIE_MAX,
    METERED_SPARTEN,
    NOTIFY_ID_ABSCHLAG_PREFIX,
    CONF_ANBIETER,
    CONF_ARBEITSPREIS,
    CONF_BEGINN,
    CONF_BONUS,
    CONF_SOFORTBONUS,
    CONF_NIEDERSCHLAG_FLAECHE,
    CONF_ZAEHLERSTAND_EINGABE,
    CONF_NIEDERSCHLAG_GEBUEHR,
    CONF_PROGNOSE,
    PROGNOSE_SAISONAL,
    PROGNOSE_LETZTE_30,
    PROGNOSE_DURCHSCHNITT,
    ENERGIE_SPARTEN,
    CONF_BRENNWERT,
    CONF_ENDE,
    CONF_ERINNERUNG_MONATE,
    CONF_KUENDIGUNGSFRIST,
    CONF_MINDESTLAUFZEIT,
    CONF_ERSTE_ZAHLUNG,
    CONF_ARCHIVIERT,
    CONF_GAS_EINHEIT,
    CONF_GRUNDPREIS,
    CONF_AUSSENZAEHLER,
    CONF_DOKUMENTE,
    CONF_DOKUMENTE_FOLGE,
    CONF_EINMALPOSTEN,
    CONF_ICON,
    CONF_PREISAENDERUNGEN,
    PREISAENDERUNG_SPARTEN,
    PREISAENDERUNG_PAUSCHAL_SPARTEN,
    CONF_HISTORIE,
    CONF_JAHRESVERBRAUCH,
    CONF_KUENDIGUNG_BESTAETIGT,
    CONF_KENNZEICHEN,
    CONF_KASKO,
    CONF_KM_PRO_JAHR,
    CONF_SB_TEILKASKO,
    CONF_SB_VOLLKASKO,
    CONF_SF_HAFTPFLICHT,
    CONF_SF_KASKO,
    CONF_KM_START,
    CONF_KUNDENNUMMER,
    CONF_MARKTLOKATION,
    CONF_NOTIFY_GESENDET,
    CONF_NOTIFY_TARGET,
    CONF_OBJEKT,
    CONF_SCHAETZEN,
    CONF_OEKOSTROM,
    CONF_PREISGARANTIE,
    CONF_SPARTE,
    CONF_TARIF,
    CONF_VERBRAUCH_LETZTE_LAUFZEIT,
    CONF_VERBRAUCH_LETZTE_LAUFZEIT_MONATE,
    CONF_VERBRAUCH_SENSOR,
    CONF_VERBRAUCH_START_WERT,
    CONF_HAUSKOSTENART,
    CONF_VERSICHERUNGSART,
    CONF_ZAEHLERNUMMER,
    CONF_ZAHLWEISE,
    CONF_ZUSTANDSZAHL,
    ABWASSER_TYP_PAUSCHAL,
    ABWASSER_TYP_PROZENT,
    ABWASSER_TYP_PREIS,
    CONF_ABWASSER_TYP,
    CONF_ARBEITSPREIS_ABWASSER,
    CONF_ARBEITSPREIS_NACHT,
    CONF_ARBEITSPREIS_SENSOR,
    CONF_ARBEITSPREIS_AUFSCHLAG,
    CONF_EINSPEISEVERGUETUNG,
    CONF_JAHRESVERBRAUCH_NACHT,
    CONF_JAHRESVERBRAUCH_TAG,
    CONF_TIERED,
    CONF_WASSER_EINHEIT,
    GAS_SPARTE,
    WASSER_SPARTE,
    NEXT_PREFIX,
    NOTIFY_ID_PREFIX,
    SPARTEN_MIGRATION,
    ZAHLWEISE_MONATE,
    SPARTE_ELECTRICITY_HT_NT,
    CONF_ARBEITSPREIS_NT,
    CONF_VERBRAUCH_SENSOR_NT,
    CONF_VERBRAUCH_START_WERT_NT,
    CONF_ZAEHLERNUMMER_NT,
)
from .werte import (
    GAS_KWH_FAKTOR,
    gas_kwh_faktor,
    gas_mess_einheit,
    f as _f,
    parse_date as _parse_date,
    wasser_einheit as _wasser_einheit,
    in_einheit as _in_einheit,
    monate_wert as _monate_wert,
    minus_months as _minus_months,
    plus_months as _plus_months,
)
from .kontakt import kontakt_fuer_folgevertrag
from .preise import (
    tiered_cost as _tiered_cost,
    extract_tiers as _extract_tiers,
    PREIS_FELDER as _PREIS_FELDER,
    preis_segmente as _preis_segmente,
    segment_am as _segment_am,
    arbeitspreis_kosten as _arbeitspreis_kosten,
    rest_arbeitspreis_kosten as _rest_arbeitspreis_kosten,
    preisaenderungen_anzeige as _preisaenderungen_anzeige,
)
from .prognose import (
    MONAT_TAGE as _MONAT_TAGE,
    standardprofil as _standardprofil,
    monatsprofil_aus_statistik as _monatsprofil_aus_statistik,
    prognose_abschnitte as _prognose_abschnitte,
    prognose_monate as _prognose_monate,
    geschaetzter_verbrauch as _geschaetzter_verbrauch,
    rest_arbeitspreis_kosten_abschnitte as _rest_arbeitspreis_kosten_abschnitte,
    integral_monate as _integral_monate,
)
from .abschlaege import (
    abschlag_bisher_gezahlt as _abschlag_bisher_gezahlt,
    einmal_summen as _einmal_summen,
    abschlag_nach_zahlungen as _abschlag_nach_zahlungen,
    abschlag_segmente as _abschlag_segmente,
    abschlag_zahlungen as _abschlag_zahlungen,
    ABSCHLAG_SPAET_MONATE,
    abschlag_naechste_laufzeit as _abschlag_naechste_laufzeit,
    verbrauch_letzte_laufzeit_aus_historie as _verbrauch_letzte_laufzeit_aus_historie,
)

if TYPE_CHECKING:
    from . import TariffyConfigEntry

_LOGGER = logging.getLogger(__name__)
SCAN_INTERVAL = timedelta(hours=6)


def _entry_sum_state(entry: dict) -> tuple[float | None, float | None]:
    s = entry.get("sum")
    st = entry.get("state")
    return (float(s) if s is not None else None, float(st) if st is not None else None)


async def _get_historic_value(
    hass: HomeAssistant, entity_id: str, at_date: date
) -> tuple[float | None, float | None]:
    """Liest 'sum' UND rohen 'state' zum Vertragsbeginn aus den Long-Term
    Statistics, als (sum, state)-Tupel.

    'sum' ist reset-sicher (wichtig fuer Sensoren, die bei
    state_class: total_increasing erlaubterweise periodisch zurueckspringen,
    z.B. manche Gaszaehler) und daher normalerweise die bevorzugte Basis. Der
    rohe 'state' wird zusaetzlich mitgeliefert, damit der Aufrufer bei einer
    Anomalie in der 'sum'-Statistik selbst (z.B. ein Baseline-Sprung durch
    einen Recorder-Neustart, siehe CHANGELOG) auf die einfache State-Differenz
    ausweichen kann, wenn kein echter Reset vorliegt (siehe
    _pick_verbrauch_delta()).
    """
    try:
        from homeassistant.components.recorder import get_instance
        from homeassistant.components.recorder.statistics import statistics_during_period

        tz = dt_util.get_default_time_zone()
        # Suche ab dem Vortag bis 3 Tage danach um den nächsten verfügbaren Wert zu finden
        start_dt = datetime.combine(at_date - timedelta(days=1), datetime.min.time()).replace(tzinfo=tz)
        end_dt = datetime.combine(at_date + timedelta(days=3), datetime.min.time()).replace(tzinfo=tz)

        instance = get_instance(hass)
        stats = await instance.async_add_executor_job(
            lambda: statistics_during_period(
                hass,
                start_dt,
                end_dt,
                statistic_ids={entity_id},
                period="hour",
                units={},
                types={"sum", "state"},
            )
        )

        entries = stats.get(entity_id, [])
        if entries:
            # Ersten Eintrag am oder nach dem Vertragsbeginn nehmen
            # In HA 2026+ liefert statistics_during_period den start-Wert als
            # Unix-Timestamp (float), nicht als datetime — beide Fälle abdecken
            at_ts = datetime.combine(at_date, datetime.min.time()).replace(tzinfo=tz).timestamp()
            for entry in entries:
                entry_start = entry.get("start")
                if entry_start is None:
                    continue
                # Normalisieren: float (Unix-ts) oder datetime → float
                if isinstance(entry_start, (int, float)):
                    entry_ts = float(entry_start)
                else:
                    entry_ts = entry_start.timestamp()
                if entry_ts >= at_ts:
                    sum_val, state_val = _entry_sum_state(entry)
                    if sum_val is not None:
                        _LOGGER.debug(
                            "Tariffy: LTS-Offset (sum) für %s am %s = %.3f (state=%s)",
                            entity_id, at_date, sum_val, state_val,
                        )
                        return sum_val, state_val
            # Fallback: letzten Eintrag vor Vertragsbeginn nehmen
            for entry in reversed(entries):
                sum_val, state_val = _entry_sum_state(entry)
                if sum_val is not None:
                    _LOGGER.debug(
                        "Tariffy: LTS-Offset (sum, vor Beginn) für %s = %.3f (state=%s)",
                        entity_id, sum_val, state_val,
                    )
                    return sum_val, state_val

        # Kein Eintrag im Suchfenster — frühesten verfügbaren LTS-Wert suchen
        # 730 Tage = 2 Jahre, deckt Sensoren ab die erst lange nach Vertragsbeginn
        # existierten (z.B. neu eingerichtete Zähler)
        stats_all = await instance.async_add_executor_job(
            lambda: statistics_during_period(
                hass,
                end_dt,
                end_dt + timedelta(days=730),
                statistic_ids={entity_id},
                period="hour",
                units={},
                types={"sum", "state"},
            )
        )
        early_entries = stats_all.get(entity_id, [])
        for entry in early_entries:
            sum_val, state_val = _entry_sum_state(entry)
            if sum_val is not None:
                _LOGGER.debug(
                    "Tariffy: Frühester LTS-Offset (sum) für %s = %.3f (Sensor existierte "
                    "noch nicht am Vertragsbeginn, state=%s)",
                    entity_id, sum_val, state_val,
                )
                return sum_val, state_val

    except Exception as err:  # noqa: BLE001
        _LOGGER.warning("Tariffy: LTS-Abfrage für %s fehlgeschlagen: %s", entity_id, err)
    return None, None


async def _get_latest_sum(hass: HomeAssistant, entity_id: str) -> tuple[float | None, float | None]:
    """Liest den neuesten verfügbaren kumulierten 'sum'-Wert UND den dazu
    gehörigen rohen 'state' aus den Long-Term Statistics, als (sum, state)-
    Tupel — siehe _get_historic_value() für den Grund, warum beide gebraucht
    werden.
    """
    try:
        from homeassistant.components.recorder import get_instance
        from homeassistant.components.recorder.statistics import statistics_during_period

        instance = get_instance(hass)
        end_dt = dt_util.now()
        start_dt = end_dt - timedelta(days=3)
        stats = await instance.async_add_executor_job(
            lambda: statistics_during_period(
                hass,
                start_dt,
                end_dt,
                statistic_ids={entity_id},
                period="hour",
                units={},
                types={"sum", "state"},
            )
        )
        entries = stats.get(entity_id, [])
        for entry in reversed(entries):
            sum_val, state_val = _entry_sum_state(entry)
            if sum_val is not None:
                return sum_val, state_val
        # Nichts in den letzten drei Tagen (z. B. ein von Hand erfasster Zaehler, dessen Sensor
        # zwischen den Ablesungen nicht verfuegbar war, oder importierte Staende): die letzte
        # vorhandene Statistikzeile, egal wie alt
        from homeassistant.components.recorder.statistics import get_last_statistics

        last = await instance.async_add_executor_job(
            lambda: get_last_statistics(hass, 1, entity_id, True, {"sum", "state"})
        )
        for entry in last.get(entity_id, []) or []:
            sum_val, state_val = _entry_sum_state(entry)
            if sum_val is not None:
                return sum_val, state_val
    except Exception as err:  # noqa: BLE001
        _LOGGER.warning("Tariffy: aktueller Sum-Wert für %s fehlgeschlagen: %s", entity_id, err)
    return None, None


# Zaehler, die in Wh oder MWh statt kWh melden (z. B. Tasmota-Lesekopf): der Verbrauch wird in kWh
# gerechnet. Andere Einheiten bleiben unveraendert (Faktor 1).
_ENERGIE_FAKTOR = {"wh": 0.001, "mwh": 1000.0}


async def _zaehler_einheit(hass: HomeAssistant, entity_id: str | None) -> str | None:
    """Einheit eines Zaehlers. Sie steht am Live-Zustand; fehlt er (z. B. kurz nach dem Start), gilt die Einheit der
    Langzeitstatistik. Wirft nie."""
    if not entity_id:
        return None
    unit = None
    state = hass.states.get(entity_id)
    if state is not None:
        unit = state.attributes.get("unit_of_measurement")
    if not unit:
        try:
            from homeassistant.components.recorder import get_instance
            from homeassistant.components.recorder.statistics import get_metadata

            instance = get_instance(hass)
            meta = await instance.async_add_executor_job(
                lambda: get_metadata(hass, statistic_ids={entity_id})
            )
            if entity_id in meta:
                unit = meta[entity_id][1].get("statistics_unit_of_measurement")
        except Exception:  # noqa: BLE001 - ohne Einheit bleibt es bei kWh
            unit = None
    return unit


async def _einheit_faktor(hass: HomeAssistant, entity_id: str | None) -> float:
    """Faktor, der den Verbrauch eines Zaehlers in kWh umrechnet: 0.001 bei Wh, 1000 bei MWh, sonst 1."""
    unit = await _zaehler_einheit(hass, entity_id)
    return _ENERGIE_FAKTOR.get(str(unit or "").strip().lower(), 1.0)


async def _gas_faktor(hass: HomeAssistant, data: dict[str, Any], sensor: str | None = None) -> float:
    """Faktor des gemessenen Verbrauchs zu kWh: nur bei Gas, sonst 1 (auch wenn Brennwert oder Zustandszahl fehlen)."""
    if data.get(CONF_SPARTE) != GAS_SPARTE:
        return 1.0
    zaehler = await _zaehler_einheit(hass, sensor or data.get(CONF_VERBRAUCH_SENSOR))
    einheit = gas_mess_einheit(data.get(CONF_GAS_EINHEIT) or "m³", zaehler)
    return gas_kwh_faktor(einheit, _f(data.get(CONF_BRENNWERT)), _f(data.get(CONF_ZUSTANDSZAHL))) or 1.0


def _pick_verbrauch_delta(
    aktuell_sum: float | None,
    offset_sum: float | None,
    aktuell_state: float | None,
    offset_state: float | None,
    faktor: float = 1.0,
) -> float | None:
    """Waehlt zwischen dem reset-sicheren 'sum'-Delta und dem einfachen
    rohen State-Delta. Bevorzugt bewusst das State-Delta, sobald der
    aktuelle Zustand nicht unter den Zustand bei Vertragsbeginn gefallen
    ist -- das ist der Normalfall (kein Reset), und macht die Berechnung
    robust gegenueber Anomalien in der Recorder-'sum'-Statistik selbst
    (z.B. ein Baseline-Sprung nach einem HA-Neustart, bei dem der rohe
    Zaehlerstand durchgehend korrekt blieb, die 'sum'-Statistik aber ploetzlich
    einen unplausiblen Sprung machte). Ist der Zustand dagegen gefallen (ein
    echter Reset, z.B. bei manchen Gaszaehlern ueblich), ist das 'sum'-Delta
    weiterhin die einzig korrekte Wahl, da es Resets bereits aufsummiert."""
    # `faktor` rechnet die Einheit des Zaehlers in kWh um (Wh, MWh), vor dem Runden
    if aktuell_state is not None and offset_state is not None and aktuell_state >= offset_state:
        return round((aktuell_state - offset_state) * faktor, 2)
    if aktuell_sum is not None and offset_sum is not None:
        return round((aktuell_sum - offset_sum) * faktor, 2)
    return None


def _verbrauch_aus_zeilen(
    zeilen: list[dict], live_state: float | None = None
) -> tuple[float | None, int]:
    """Verbrauch aus aufeinanderfolgenden Statistikzeilen (je 'sum' und 'state'), robust gegen
    Brueche in der Summenreihe. Gibt (verbrauch, anzahl_brueche) zurueck.

    Normalfall: der Zuwachs von 'sum' zwischen zwei Zeilen. Faellt 'sum' dagegen (die Reihe ist
    neu bei einem kleineren Wert angefangen, z. B. weil der Sensor neu angelegt oder die Statistik
    beschaedigt wurde), zaehlt fuer diesen Schritt der Zuwachs des rohen Zaehlerstands; ist auch
    der gefallen, gilt das als Zaehlerwechsel und der neue Stand zaehlt ab 0 -- wie bei
    total_increasing. Ein Live-Zustand ueber dem letzten Statistikstand wird noch addiert."""
    verbrauch = 0.0
    brueche = 0
    vorher: tuple[float | None, float | None] | None = None
    for zeile in zeilen:
        s, st = _entry_sum_state(zeile)
        if s is None and st is None:
            continue
        if vorher is not None:
            ps, pst = vorher
            if s is not None and ps is not None and s >= ps:
                verbrauch += s - ps
            elif st is not None and pst is not None:
                if s is not None and ps is not None:
                    brueche += 1
                verbrauch += st - pst if st >= pst else st
        vorher = (s, st)
    if vorher is None:
        return None, 0
    letzter_state = vorher[1]
    if live_state is not None and letzter_state is not None and live_state > letzter_state:
        verbrauch += live_state - letzter_state
    return verbrauch, brueche


async def _get_verbrauch_gestueckelt(
    hass: HomeAssistant, entity_id: str, beginn: date, live_state: float | None = None
) -> tuple[float | None, int]:
    """Verbrauch seit Vertragsbeginn, Zeile fuer Zeile aus der Langzeitstatistik zusammengesetzt
    (siehe _verbrauch_aus_zeilen). Nur fuer den Fall gedacht, dass die einfache Differenz
    unplausibel (negativ) ist: liest alle Stundenzeilen seit Beginn. Wirft nie."""
    try:
        from homeassistant.components.recorder import get_instance
        from homeassistant.components.recorder.statistics import statistics_during_period

        tz = dt_util.get_default_time_zone()
        start_dt = datetime.combine(beginn, datetime.min.time()).replace(tzinfo=tz)
        stats = await get_instance(hass).async_add_executor_job(
            lambda: statistics_during_period(
                hass,
                start_dt,
                None,
                statistic_ids={entity_id},
                period="hour",
                units={},
                types={"sum", "state"},
            )
        )
        return _verbrauch_aus_zeilen(stats.get(entity_id, []), live_state)
    except Exception as err:  # noqa: BLE001
        _LOGGER.warning("Tariffy: Statistikzeilen für %s nicht lesbar: %s", entity_id, err)
    return None, 0


async def _get_average_price(
    hass: HomeAssistant, entity_id: str, start: datetime, end: datetime
) -> float | None:
    """Liest den mittleren Sensorwert (z.B. Boersen-/Spotpreis eines
    dynamischen Stromtarifs) ueber den angegebenen Zeitraum aus den
    Long-Term Statistics ('mean'). Gibt None zurueck, wenn (noch) keine
    Statistik vorliegt — der Aufrufer faellt dann auf den manuell
    eingegebenen Arbeitspreis zurueck."""
    try:
        from homeassistant.components.recorder import get_instance
        from homeassistant.components.recorder.statistics import statistics_during_period

        instance = get_instance(hass)
        stats = await instance.async_add_executor_job(
            lambda: statistics_during_period(
                hass, start, end,
                statistic_ids={entity_id},
                period="hour",
                units={},
                types={"mean"},
            )
        )
        means = [
            entry["mean"] for entry in stats.get(entity_id, [])
            if entry.get("mean") is not None
        ]
        if means:
            return sum(means) / len(means)
    except Exception as err:  # noqa: BLE001
        _LOGGER.warning(
            "Tariffy: Durchschnittspreis-Abfrage für %s fehlgeschlagen: %s",
            entity_id, err,
        )
    return None


# Die ersten Tage einer Laufzeit, in denen die Hochrechnung den laufenden Tag anteilig mitzaehlt.
HOCHRECHNUNG_ANFANG_TAGE = 14


class TariffyCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Hält Vertragsdaten aktuell, schaltet Tarife und erinnert an Kündigungen."""

    def __init__(self, hass: HomeAssistant, entry: "TariffyConfigEntry") -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=entry.title,
            update_interval=SCAN_INTERVAL,
        )
        self.entry = entry
        self._verbrauch_offset: float | None = None
        self._verbrauch_offset_state: float | None = None
        self._verbrauch_offset_date: date | None = None
        # Niedertarif-Register beim Zweizaehlertarif (SPARTE_ELECTRICITY_HT_NT)
        # -- eigener Cache, unabhaengig vom Hochtarif-Register oben.
        self._verbrauch_offset_nt: float | None = None
        self._verbrauch_offset_state_nt: float | None = None
        self._verbrauch_offset_date_nt: date | None = None
        # Aussenzaehler eines Wasservertrags: Offset je Sensor (Datum, sum, state)
        self._aussen_offsets: dict[str, tuple[date, float, float | None]] = {}
        # Preisaenderungen: Zaehler-Offset (sum, state) je Stichtag aus der Langzeitstatistik
        self._preis_offsets: dict[date, tuple[float, float | None]] = {}
        # Monatswerte der Zaehler fuer die saisonale Prognose (einmal pro Tag gelesen)
        self._monatswerte_cache: tuple[tuple[tuple[str, ...], date], dict[tuple[int, int], float]] | None = None
        # Fuer den Diagnose-Download und die Warnung im Log: wie der
        # Verbrauch beim letzten Update ermittelt wurde (siehe diagnostics.py).
        self.verbrauch_diag: dict[str, Any] = {}
        self._verbrauch_war_unbekannt = False
        # Brueche in der Summenreihe der Statistik beim letzten Update (siehe _verbrauch_delta)
        self._statistik_brueche = 0
        self._bruch_gemeldet = False
        # Anfangsstand groesser als der aktuelle Zaehlerstand (Zaehlertausch): beim letzten Update rechnete die
        # Statistik statt des Anfangsstands (Hinweis im Panel)
        self._startwert_zu_hoch = False
        # Vertrag "Abfallgebuehren" mit Behaeltern: Termine, Nachfragen, Zaehler (leerungen.py; sonst None)
        self.leerungen: Any = None

        async def _startup_refresh(_event: Any = None) -> None:
            """Refresh nach HA-Start, damit LTS-Daten verfügbar sind."""
            if entry.data.get(CONF_VERBRAUCH_SENSOR):
                await self.async_refresh()

        if hass.is_running:
            # Setup/Reload passiert nach dem eigentlichen HA-Start (z.B. Optionen
            # geaendert, Integration neu geladen) -- EVENT_HOMEASSISTANT_STARTED
            # feuert dann nicht erneut, also direkt refreshen statt zu warten.
            hass.async_create_task(_startup_refresh())
        else:
            # Bewusst NICHT ueber entry.async_on_unload() nachverfolgt: ein
            # "listen_once"-Listener entfernt sich nach dem einmaligen Feuern
            # automatisch selbst. Wuerde man ihn trotzdem in async_on_unload
            # registrieren, versucht ein spaeteres Neuladen/Entladen -- nachdem
            # das Event laengst gefeuert und der Listener sich schon selbst
            # entfernt hat -- ihn ein zweites Mal zu entfernen und wirft
            # "Unable to remove unknown job listener".
            hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STARTED, _startup_refresh)

        async def _midnight_refresh(_now: Any) -> None:
            """Prueft den Tarifwechsel exakt bei Datumswechsel, nicht erst
            beim naechsten 6h-Poll."""
            await self.async_refresh()

        entry.async_on_unload(
            async_track_time_change(hass, _midnight_refresh, hour=0, minute=0, second=1)
        )

    def _abfall_anzeige(
        self,
        data: dict[str, Any],
        kosten: dict[str, Any] | None,
        termine: list[tuple[date, str]],
        heute: date,
    ) -> dict[str, Any]:
        """Was das Panel zu Behaeltern, Terminen und offenen Fragen zeigt. Ohne Adresse des Kalenders und ohne die
        Benachrichtigungsziele (das Panel sieht jeder Benutzer; Administratoren holen sie mit tariffy/abfall_einstellungen)."""
        cfg = abfall_mod.einstellungen(data)
        speicher = abfallkalender.speicher_cached(self.hass)
        info = speicher.info(self.entry.entry_id) if speicher is not None else {}
        kommend = [(t, s) for t, s in termine if t >= heute]
        return {
            **(kosten or {"behaelter": [], "kosten_bisher": 0.0, "kosten_rest": 0.0, "kosten_jahr": 0.0}),
            "quelle": "url" if cfg.get("url") else "kalender" if cfg.get("kalender") else None,
            "kalender": cfg.get("kalender"),
            "uhrzeit": abfall_mod.uhrzeit(data).strftime("%H:%M"),
            "vortag": bool(cfg.get("vortag", True)),
            "jahresgebuehr": abfall_mod.jahresgebuehr(data),
            "ziele_anzahl": len(cfg.get("ziele") or []),
            "offen": [
                {"datum": tag, "behaelter": ids}
                for tag, ids in sorted(abfall_mod.offen(data, heute).items())
            ],
            "abgerufen": info.get("abgerufen"),
            "fehler": info.get("fehler"),
            "termine_anzahl": len(kommend),
            "termine": [{"datum": t, "titel": s.strip()} for t, s in kommend[:12]],
            "titel_gefunden": abfallkalender.titel_gefunden(termine),
        }

    @property
    def _notification_id(self) -> str:
        return f"{NOTIFY_ID_PREFIX}{self.entry.entry_id}"

    @property
    def _abschlag_notification_id(self) -> str:
        return f"{NOTIFY_ID_ABSCHLAG_PREFIX}{self.entry.entry_id}"

    # ------------------------------------------------------------- Historie
    def _historie_eintrag(self, heute: date, schluss: dict[str, Any] | None = None) -> dict[str, Any]:
        """Die auslaufende Laufzeit als Eintrag der Vertragshistorie.

        Nur Werte, die das Panel ohnehin zeigt (keine Kunden- oder
        Zaehlernummern). Die Summen stammen aus der letzten Berechnung.
        Mit Schlussablesung zaehlt die Schlussrechnung (Verbrauch bis zum
        gemeldeten Stand) statt des Stands von heute; `schluss` ist deren
        Verbrauch, falls die letzte Berechnung fehlt (Wechsel nach einem Start)."""
        alt = self.entry.data
        d = self.data or {}
        kredit = alt.get(CONF_SPARTE) == SPARTE_LOAN

        def _zahl(wert: Any) -> float | None:
            zahl = _f(wert)
            return round(zahl, 2) if zahl is not None else None

        alt_beginn = _parse_date(alt.get(CONF_BEGINN))
        if alt.get(CONF_PREISAENDERUNGEN) and alt_beginn is not None:
            preise = _segment_am(_preis_segmente(alt, alt_beginn), heute)
        else:
            preise = {feld: _f(alt.get(key)) for feld, key in zip(
                _PREIS_FELDER, (CONF_ARBEITSPREIS, CONF_GRUNDPREIS, CONF_ABSCHLAG)
            )}

        return {
            "sparte": alt.get(CONF_SPARTE),
            "anbieter": alt.get(CONF_ANBIETER),
            "tarif": alt.get(CONF_TARIF),
            "beginn": alt.get(CONF_BEGINN),
            "ende": alt.get(CONF_ENDE) or heute.isoformat(),
            # bei Preisaenderungen im Vertrag die zuletzt gueltigen Werte
            "arbeitspreis": preise["arbeitspreis"],
            "grundpreis": preise["grundpreis"],
            "abschlag": preise["abschlag"],
            # die Boni gehoeren zu dieser Laufzeit: Sofortbonus und Neukundenbonus senken ihre
            # Kosten, der Neukundenbonus ist im Saldo der Jahresrechnung enthalten
            "kosten": _zahl(
                d.get("kredit_gezahlt")
                if kredit
                else (
                    d["kosten_bisher"] - (_f(alt.get(CONF_BONUS)) or 0) - (_f(alt.get(CONF_SOFORTBONUS)) or 0)
                    if d.get("kosten_bisher") is not None
                    else None
                )
            ),
            "abschlag_gezahlt": _zahl(d.get("abschlag_bisher_gezahlt")),
            "saldo": _zahl(
                d["guthaben_bisher"] + (0 if kredit else (_f(alt.get(CONF_BONUS)) or 0))
                if d.get("guthaben_bisher") is not None
                else None
            ),
            "verbrauch": _zahl(d.get("verbrauch_bisher")),
            "abgeschlossen": heute.isoformat(),
            **self._historie_schluss(alt, d, schluss),
            # ohne Zaehler aus dem Jahresverbrauch geschaetzt (Verbrauch, Kosten und Saldo)
            **({"geschaetzt": True} if d.get("verbrauch_geschaetzt") else {}),
            **(
                {
                    "kredit_summe": _zahl(alt.get(CONF_KREDIT_SUMME)),
                    "sollzins": _f(alt.get(CONF_SOLLZINS)),
                    "effektivzins": _f(alt.get(CONF_EFFEKTIVZINS)),
                    "restschuld": _zahl(d.get("kredit_restschuld")),
                    "zinsen": _zahl(d.get("kredit_zinsen_bisher")),
                }
                if kredit
                else {}
            ),
        }

    def _historie_schluss(
        self, alt: Any, d: dict[str, Any], schluss: dict[str, Any] | None
    ) -> dict[str, Any]:
        """Die Werte der Schlussrechnung fuer den Historien-Eintrag (leer ohne Schlussablesung)."""
        ablesung = schluss_mod.lesen(dict(alt))
        if ablesung is None:
            return {}
        bonus = _f(alt.get(CONF_BONUS)) or 0.0
        sofort = _f(alt.get(CONF_SOFORTBONUS)) or 0.0
        werte: dict[str, Any] = {
            "zaehlerstand_ende": ablesung["zaehlerstand"],
            "ablesedatum": ablesung["datum"].isoformat(),
            "quelle": "ablesung",
        }
        if ablesung["zaehlerstand_nt"] is not None:
            werte["zaehlerstand_ende_nt"] = ablesung["zaehlerstand_nt"]
        verbrauch = d.get("schluss_verbrauch")
        if verbrauch is None and schluss:
            verbrauch = schluss.get("verbrauch")
        if verbrauch is not None:
            werte["verbrauch"] = round(verbrauch, 2)
        kosten = _f(d.get("schluss_kosten"))
        abschlaege = _f(d.get("schluss_abschlaege"))
        if kosten is not None:
            werte["kosten"] = round(kosten - bonus - sofort, 2)
        if abschlaege is not None:
            werte["abschlag_gezahlt"] = round(abschlaege, 2)
        if kosten is not None and abschlaege is not None:
            werte["saldo"] = round(abschlaege - kosten + bonus, 2)
        return werte

    def _gesamtkosten(
        self,
        data: dict[str, Any],
        beginn: date | None,
        kosten_bisher: float | None,
        abschlag_bisher: float | None,
        archiviert: bool,
        einmal: float = 0.0,
    ) -> dict[str, Any]:
        """Kosten ueber alle Laufzeiten des Vertrags: die frueheren aus der Historie plus die
        laufende. Bei einem archivierten Vertrag steht die letzte Laufzeit schon in der Historie
        (das Archivieren legt sie dort ab), sie wird nicht doppelt gezaehlt."""
        historie = list(data.get(CONF_HISTORIE) or [])
        summe = 0.0
        vollstaendig = True
        beginne: list[date] = []
        for term in historie:
            kosten = _f(term.get("kosten"))
            if kosten is None:
                kosten = _f(term.get("abschlag_gezahlt"))
            if kosten is None:
                vollstaendig = False
            else:
                summe += kosten
            fruehester = _parse_date(term.get(CONF_BEGINN))
            if fruehester is not None:
                beginne.append(fruehester)
        laufzeiten = len(historie)
        if not archiviert:
            laufzeiten += 1
            laufende = kosten_bisher if kosten_bisher is not None else abschlag_bisher
            if laufende is None:
                vollstaendig = False
            else:
                summe += laufende
            if beginn is not None:
                beginne.append(beginn)
        summe -= einmal  # Bonus (positiv) senkt, Rechnung (negativ) erhoeht die Kosten
        return {
            "kosten_gesamt": round(summe, 2) if (summe or vollstaendig) else None,
            "kosten_gesamt_vollstaendig": vollstaendig,
            "laufzeiten_anzahl": laufzeiten,
            "seit": min(beginne) if beginne else None,
        }

    async def async_archive(self) -> None:
        """Archiviert den abgelaufenen Vertrag: ein Merker plus die letzte Laufzeit
        als Historien-Eintrag. Nichts wird geloescht, alle Entitaeten bleiben."""
        await self._dismiss_notifications()
        heute = dt_util.now().date()
        historie = list(self.entry.data.get(CONF_HISTORIE) or [])
        # die verknuepften Dokumente gehen mit der Laufzeit ins Archiv (beim Wiederherstellen kommen sie zurueck)
        historie.append(
            dokumente_mod.in_laufzeit(
                {**self._historie_eintrag(heute), "archiviert": True}, dokumente_mod.liste(self.entry.data)
            )
        )
        data = {
            **self.entry.data,
            CONF_ARCHIVIERT: heute.isoformat(),
            CONF_HISTORIE: historie[-HISTORIE_MAX:],
        }
        data.pop(CONF_DOKUMENTE, None)
        self.hass.config_entries.async_update_entry(self.entry, data=data)
        # sofort neu berechnen (async_request_refresh waere entprellt)
        await self.async_refresh()

    async def async_restore(self) -> None:
        """Holt einen archivierten Vertrag zurueck."""
        data = dict(self.entry.data)
        data.pop(CONF_ARCHIVIERT, None)
        historie = list(data.get(CONF_HISTORIE) or [])
        for position in range(len(historie) - 1, -1, -1):
            if historie[position].get("archiviert"):
                # der Eintrag, den das Archivieren angelegt hat; seine Dokumente gehoeren wieder zum Vertrag
                zurueck = dokumente_mod.liste(historie[position], dokumente_mod.LAUFZEIT_KEY)
                if zurueck:
                    vorhanden = dokumente_mod.liste(data)
                    schon = {(item.get("paperless_entry"), item.get("id")) for item in vorhanden}
                    data[CONF_DOKUMENTE] = vorhanden + [
                        item for item in zurueck if (item.get("paperless_entry"), item.get("id")) not in schon
                    ]
                del historie[position]
                break
        if historie:
            data[CONF_HISTORIE] = historie
        else:
            data.pop(CONF_HISTORIE, None)
        self.hass.config_entries.async_update_entry(self.entry, data=data)
        await self.async_refresh()

    async def _dismiss_notifications(self) -> None:
        for notification_id in (self._notification_id, self._abschlag_notification_id):
            await self.hass.services.async_call(
                "persistent_notification",
                "dismiss",
                {"notification_id": notification_id},
                blocking=True,
            )

    # -------------------------------------------------------------- Wechsel
    async def _verbrauch_letzte_365_tage(self, sensoren: list[str], heute: date) -> float | None:
        """Verbrauch der letzten 365 Tage aus der Langzeitstatistik, ueber alle Zaehler summiert. None, wenn fuer
        einen Zaehler die Statistik fehlt oder nichts gezaehlt wurde (Zaehlertausch)."""
        stichtag = heute - timedelta(days=365)
        gesamt = 0.0
        for sensor in sensoren:
            teil = await self._verbrauch_bisher_fuer_sensor(
                sensor, None, stichtag, lambda entity_id, tag: _get_historic_value(self.hass, entity_id, tag)
            )
            if teil is None or teil <= 0:
                return None
            gesamt += teil
        return round(gesamt, 1)

    def _switch_now(self, verbrauch_letzte: float | None = None, schluss: dict[str, Any] | None = None) -> None:
        """Der Folgevertrag wird der Vertrag. `schluss` ist der Verbrauch bis zur Schlussablesung (siehe
        _schluss_verbrauch): mit ihr gehen der gemeldete Verbrauch in die Historie und der gemeldete Stand als
        Anfangsstand in den Folgevertrag."""
        nxt = dict(self.entry.options)
        if not nxt:
            return
        historie = list(self.entry.data.get(CONF_HISTORIE) or [])
        # die Dokumente des endenden Vertrags gehoeren zu seiner Laufzeit: sie gehen mit ihr in die Historie
        bisherige = dokumente_mod.liste(self.entry.data)
        if not self.entry.data.get(CONF_ARCHIVIERT):  # sonst steht die Laufzeit schon drin
            eintrag = self._historie_eintrag(dt_util.now().date(), schluss)
            # Die alte Laufzeit endet am Tag vor dem Wechsel, auch wenn ihr eingetragenes Vertragsende spaeter
            # liegt (zum Beispiel weil der Folgevertrag frueher beginnt); sonst ueberlappen sich die Laufzeiten
            # (uebernommen aus weskona/tariffy 1.33.3, #140 dort)
            neuer_beginn = _parse_date(nxt.get(NEXT_PREFIX + CONF_BEGINN))
            alt_ende = _parse_date(self.entry.data.get(CONF_ENDE))  # ohne Ende bleibt es beim Wechseltag
            alt_beginn = _parse_date(eintrag.get("beginn"))
            if neuer_beginn is not None and alt_ende is not None and alt_ende >= neuer_beginn:
                gekappt = neuer_beginn - timedelta(days=1)
                if alt_beginn is None or gekappt >= alt_beginn:
                    eintrag["ende"] = gekappt.isoformat()
            historie.append(dokumente_mod.in_laufzeit(eintrag, bisherige))
        elif bisherige:  # nach dem Archivieren noch verknuepft: zum archivierten Eintrag
            for position in range(len(historie) - 1, -1, -1):
                if historie[position].get("archiviert"):
                    historie[position] = dokumente_mod.in_laufzeit(historie[position], bisherige)
                    break
        new_data: dict[str, Any] = {
            CONF_HISTORIE: historie[-HISTORIE_MAX:],
            CONF_SPARTE: self.entry.data.get(CONF_SPARTE),
            CONF_ERINNERUNG_MONATE: self.entry.data.get(CONF_ERINNERUNG_MONATE, "0"),
            # Einmalposten gehoeren zum Vertrag (auch in die Gesamtkosten ueber alle Laufzeiten)
            **(
                {CONF_EINMALPOSTEN: self.entry.data[CONF_EINMALPOSTEN]}
                if self.entry.data.get(CONF_EINMALPOSTEN)
                else {}
            ),
            # die Aussenzaehler bleiben angeschlossen; ihr Startwert gehoerte zum alten Vertrag
            **(
                {
                    CONF_AUSSENZAEHLER: [
                        {key: value for key, value in zaehler.items() if key != "start_wert"}
                        for zaehler in self.entry.data[CONF_AUSSENZAEHLER]
                    ]
                }
                if self.entry.data.get(CONF_AUSSENZAEHLER)
                else {}
            ),
            # die fuer den Folgevertrag hinterlegten Dokumente sind ab jetzt die des Vertrags
            **(
                {CONF_DOKUMENTE: dokumente_mod.liste(self.entry.data, CONF_DOKUMENTE_FOLGE)}
                if dokumente_mod.liste(self.entry.data, CONF_DOKUMENTE_FOLGE)
                else {}
            ),
            # das eigene Icon gehoert zum Vertrag
            **({CONF_ICON: self.entry.data[CONF_ICON]} if self.entry.data.get(CONF_ICON) else {}),
            # Behaelter, ihre Leerungen und der Abfallkalender gehoeren zum Vertrag; gezaehlt wird je Laufzeit ab Beginn
            **{key: self.entry.data[key] for key in (CONF_ABFALL, CONF_BEHAELTER) if self.entry.data.get(key)},
            # die Erinnerung haengt an der Kuendigungsfrist: sie bleibt beim Wechsel erhalten
            **(
                {CONF_KUENDIGUNGSFRIST: self.entry.data[CONF_KUENDIGUNGSFRIST]}
                if self.entry.data.get(CONF_KUENDIGUNGSFRIST) not in (None, "")
                else {}
            ),
            CONF_NOTIFY_TARGET: self.entry.data.get(CONF_NOTIFY_TARGET),
            # der Folgevertrag bleibt im selben Objekt
            **({CONF_OBJEKT: self.entry.data[CONF_OBJEKT]} if self.entry.data.get(CONF_OBJEKT) else {}),
            # Zaehler und Einstellungen gehoeren zum Vertrag, nicht zur Laufzeit: Zaehlerstand-Eingabe
            # (Zahl-Helfer fuer "Zaehlerstand erfassen"), Prognose-Methode und Abschlagswarnung
            **{
                key: self.entry.data[key]
                for key in (
                    CONF_ZAEHLERSTAND_EINGABE, CONF_PROGNOSE, CONF_ABSCHLAG_WARNUNG, CONF_ABSCHLAG_WARNUNG_SCHWELLE,
                    CONF_SCHAETZEN,
                )
                if self.entry.data.get(key) not in (None, "")
            },
        }
        for feld in BASIS_FELDER:
            wert = nxt.get(NEXT_PREFIX + feld)
            if feld == CONF_BONUS:
                # ein Bonus gehoert zu genau einer Laufzeit und geht nicht auf den Folgevertrag ueber
                if wert not in (None, ""):
                    new_data[feld] = wert
                continue
            new_data[feld] = wert if wert not in (None, "") else self.entry.data.get(feld)
        if new_data.get(CONF_ZAHLWEISE) is None:  # Verbrauchsvertraege haben keine Zahlweise
            new_data.pop(CONF_ZAHLWEISE, None)
        # Kontaktdaten: beim selben Anbieter alle, sonst nur die Notiz
        new_data.update(kontakt_fuer_folgevertrag(dict(self.entry.data), nxt.get(NEXT_PREFIX + CONF_ANBIETER)))
        # der an den Anbieter gemeldete Schlussstand ist der Anfangsstand des Folgevertrags (am selben Zaehler)
        new_data.update(schluss_mod.startwert_fuer_folgevertrag(dict(self.entry.data), new_data))
        # Verbrauch der letzten Laufzeit einfrieren — inkl. ihrer tatsächlichen
        # Dauer in Monaten, damit empfohlener_abschlag nicht von einem festen
        # 12-Monats-Jahr ausgehen muss.
        alte_laufzeit_monate: float | None = None
        alte_beginn = _parse_date(self.entry.data.get(CONF_BEGINN))
        if alte_beginn is not None:
            heute = dt_util.now().date()
            alte_laufzeit_monate = round((heute - alte_beginn).days / 30.44, 2)
        if schluss and schluss.get("verbrauch") is not None:
            # gemeldet ist gemeldet: der Verbrauch bis zur Schlussablesung, ueber die Zeit bis zu ihrem Datum
            verbrauch_letzte = schluss["verbrauch"]
            if alte_beginn is not None:
                alte_laufzeit_monate = round(
                    max(1, (schluss["ablesung"]["datum"] - alte_beginn).days) / 30.44, 2
                )
        if verbrauch_letzte is not None:
            new_data[CONF_VERBRAUCH_LETZTE_LAUFZEIT] = verbrauch_letzte
            if alte_laufzeit_monate is not None:
                new_data[CONF_VERBRAUCH_LETZTE_LAUFZEIT_MONATE] = alte_laufzeit_monate
        elif self.entry.data.get(CONF_VERBRAUCH_LETZTE_LAUFZEIT) is not None:
            new_data[CONF_VERBRAUCH_LETZTE_LAUFZEIT] = self.entry.data[CONF_VERBRAUCH_LETZTE_LAUFZEIT]
            if self.entry.data.get(CONF_VERBRAUCH_LETZTE_LAUFZEIT_MONATE) is not None:
                new_data[CONF_VERBRAUCH_LETZTE_LAUFZEIT_MONATE] = self.entry.data[CONF_VERBRAUCH_LETZTE_LAUFZEIT_MONATE]
        _LOGGER.info(
            "Tariffy '%s': automatischer Wechsel zu '%s' (%s) — Verbrauch letzte Laufzeit: %s",
            self.entry.title,
            new_data.get(CONF_ANBIETER),
            new_data.get(CONF_TARIF),
            verbrauch_letzte,
        )
        # Offset zurücksetzen — neuer Vertrag, neuer Startpunkt
        self._verbrauch_offset = None
        self._verbrauch_offset_state = None
        self._verbrauch_offset_date = None
        self._verbrauch_offset_nt = None
        self._verbrauch_offset_state_nt = None
        self._verbrauch_offset_date_nt = None
        self._aussen_offsets = {}
        self._preis_offsets = {}
        self.hass.config_entries.async_update_entry(
            self.entry, data=new_data, options={}
        )
        # Which sensors exist (night rate, tiered, ...) is decided once when the
        # entry is set up, so the new contract may need a different set. Reload
        # like the removed update listener did on every entry change.
        self.hass.config_entries.async_schedule_reload(self.entry.entry_id)

    async def async_force_switch(self) -> None:
        verbrauch_letzte = await self._verbrauch_letzte_laufzeit_jetzt()
        self._switch_now(verbrauch_letzte, await self._schluss_verbrauch(dict(self.entry.data)))

    # ------------------------------------------------------------ Kündigung
    async def async_confirm_kuendigung(self) -> None:
        await self.hass.services.async_call(
            "persistent_notification",
            "dismiss",
            {"notification_id": self._notification_id},
            blocking=True,
        )
        self.hass.config_entries.async_update_entry(
            self.entry,
            data={**self.entry.data, CONF_KUENDIGUNG_BESTAETIGT: True},
        )
        await self.async_request_refresh()

    def _titel(self) -> str:
        """Name des Vertrags fuer Meldungen; mit mehreren Objekten steht das Objekt davor."""
        objekte = objekte_cache(self.hass)
        if objekte is not None and len(objekte.items) > 1:
            name = objekte.name(self.entry.data.get(CONF_OBJEKT))
            if name:
                return f"{name} · {self.entry.title}"
        return self.entry.title

    async def _send_notify(self, title: str, message: str) -> None:
        target = self.entry.data.get(CONF_NOTIFY_TARGET)
        if not target:
            return
        try:
            await self.hass.services.async_call(
                "notify", target, {"title": title, "message": message}
            )
        except Exception as err:  # noqa: BLE001
            _LOGGER.warning("notify.%s nicht erreichbar (%s)", target, err)

    async def _handle_reminder(
        self, aktiv: bool, ende: date | None, data: dict[str, Any]
    ) -> None:
        if not aktiv:
            return
        frist = _monate_wert(data.get(CONF_KUENDIGUNGSFRIST))
        kuendigung_bis = _minus_months(ende, frist) if (ende is not None and frist) else None
        title = f"Kündigung: {self._titel()}"
        ende_str = ende.isoformat() if ende else "?"
        message = (
            f"Vertrag **{data.get(CONF_ANBIETER) or ''}** "
            f"({data.get(CONF_TARIF) or ''}) läuft am **{ende_str}** aus.\n\n"
            + (
                f"Kündigungsfrist {frist} Monat(e): Die Kündigung muss **bis {kuendigung_bis.isoformat()}** "
                f"vorliegen. Erinnerung {data.get(CONF_ERINNERUNG_MONATE)} Monat(e) vorher. "
                if frist and kuendigung_bis
                else f"Erinnerung {data.get(CONF_ERINNERUNG_MONATE)} Monat(e) vorher. "
            )
            + "Bitte rechtzeitig kündigen oder den Folgevertrag eintragen.\n\n"
            "_Diese Meldung bleibt bestehen, bis du sie über den Button "
            "'Kündigung bestätigen' quittierst._"
        )
        await self.hass.services.async_call(
            "persistent_notification",
            "create",
            {
                "notification_id": self._notification_id,
                "title": title,
                "message": message,
            },
        )
        if not data.get(CONF_NOTIFY_GESENDET):
            await self._send_notify(title, message)
            self.hass.config_entries.async_update_entry(
                self.entry, data={**self.entry.data, CONF_NOTIFY_GESENDET: True}
            )

    # ------------------------------------------------------ Abschlag-Warnung
    async def async_confirm_abschlag_warnung(self) -> None:
        await self.hass.services.async_call(
            "persistent_notification",
            "dismiss",
            {"notification_id": self._abschlag_notification_id},
            blocking=True,
        )
        self.hass.config_entries.async_update_entry(
            self.entry,
            data={**self.entry.data, CONF_ABSCHLAG_WARNUNG_BESTAETIGT: True},
        )
        await self.async_request_refresh()

    async def _handle_abschlag_warnung(
        self,
        aktiv: bool,
        prognose_real: float | None,
        abschlag_empfehlung: float | None,
        data: dict[str, Any],
        *,
        kurz_vor_ende: bool = False,
        naechste_laufzeit: float | None = None,
    ) -> None:
        if not aktiv:
            # Bestaetigt-/Gesendet-Flags zuruecksetzen, damit eine kuenftige
            # neue Nachzahlungs-Warnung (z.B. nach Tarifwechsel oder
            # Abschlagserhoehung und erneuter Verschlechterung) wieder frisch
            # ausgeloest wird, statt dauerhaft unterdrueckt zu bleiben.
            if data.get(CONF_ABSCHLAG_WARNUNG_BESTAETIGT) or data.get(
                CONF_ABSCHLAG_WARNUNG_NOTIFY_GESENDET
            ):
                self.hass.config_entries.async_update_entry(
                    self.entry,
                    data={
                        **self.entry.data,
                        CONF_ABSCHLAG_WARNUNG_BESTAETIGT: False,
                        CONF_ABSCHLAG_WARNUNG_NOTIFY_GESENDET: False,
                    },
                )
            return
        if data.get(CONF_ABSCHLAG_WARNUNG_BESTAETIGT):
            return
        title = f"Abschlag zu niedrig: {self._titel()}"
        if kurz_vor_ende:
            # wenige Wochen vor dem Ende ist ein Monatsbetrag fuer den Rest unsinnig hoch: die Nachzahlung kommt mit
            # der Schlussrechnung, geplant wird der Abschlag der naechsten Laufzeit
            empfehlung_zeile = (
                "Das Vertragsende ist nah, die Nachzahlung kommt mit der Schlussrechnung."
                + (
                    f" Für die nächste Laufzeit passt ein Abschlag von ca. **{naechste_laufzeit:.2f} €/Monat**."
                    if naechste_laufzeit
                    else ""
                )
                + "\n\n"
            )
        else:
            empfehlung_zeile = (
                f"Empfehlung: Abschlag für die restliche Laufzeit auf ca. "
                f"**{abschlag_empfehlung:.2f} €/Monat** anpassen.\n\n"
                if abschlag_empfehlung is not None
                else ""
            )
        message = (
            f"Beim aktuellen Verbrauch ist am Vertragsende eine Nachzahlung "
            f"von ca. **{abs(prognose_real):.2f} €** zu erwarten.\n\n"
            f"{empfehlung_zeile}"
            "_Diese Meldung bleibt bestehen, bis du sie über den Button "
            "'Abschlag-Warnung bestätigen' quittierst._"
        )
        await self.hass.services.async_call(
            "persistent_notification",
            "create",
            {
                "notification_id": self._abschlag_notification_id,
                "title": title,
                "message": message,
            },
        )
        if not data.get(CONF_ABSCHLAG_WARNUNG_NOTIFY_GESENDET):
            await self._send_notify(title, message)
            self.hass.config_entries.async_update_entry(
                self.entry,
                data={**self.entry.data, CONF_ABSCHLAG_WARNUNG_NOTIFY_GESENDET: True},
            )

    # ------------------------------------------------- Verbrauch Hochrechnung
    async def _get_verbrauch_offset(
        self, entity_id: str, beginn: date
    ) -> tuple[float | None, float | None]:
        """Holt (sum, state) zum Vertragsbeginn (einmalig, dann gecacht)."""
        if (
            self._verbrauch_offset is not None
            and self._verbrauch_offset_date == beginn
        ):
            return self._verbrauch_offset, self._verbrauch_offset_state

        sum_val, state_val = await _get_historic_value(self.hass, entity_id, beginn)
        if sum_val is not None:
            self._verbrauch_offset = sum_val
            self._verbrauch_offset_state = state_val
            self._verbrauch_offset_date = beginn
            _LOGGER.debug(
                "Tariffy '%s': Verbrauch-Offset zum %s = %.2f (state=%s)",
                self.entry.title, beginn, sum_val, state_val,
            )
        return sum_val, state_val

    async def _get_verbrauch_offset_nt(
        self, entity_id: str, beginn: date
    ) -> tuple[float | None, float | None]:
        """Wie _get_verbrauch_offset(), aber fuer das Niedertarif-Register
        beim Zweizaehlertarif — eigener Cache, da Hoch- und Niedertarif
        unabhaengige Sensoren mit potenziell unterschiedlicher LTS-Historie
        sind."""
        if (
            self._verbrauch_offset_nt is not None
            and self._verbrauch_offset_date_nt == beginn
        ):
            return self._verbrauch_offset_nt, self._verbrauch_offset_state_nt

        sum_val, state_val = await _get_historic_value(self.hass, entity_id, beginn)
        if sum_val is not None:
            self._verbrauch_offset_nt = sum_val
            self._verbrauch_offset_state_nt = state_val
            self._verbrauch_offset_date_nt = beginn
            _LOGGER.debug(
                "Tariffy '%s': Verbrauch-Offset (NT) zum %s = %.2f (state=%s)",
                self.entry.title, beginn, sum_val, state_val,
            )
        return sum_val, state_val

    async def _aktueller_zaehlerstand(self, sensor_id: str) -> float | None:
        """Aktueller roher Zaehlerstand fuer die Berechnung mit manuellem
        Startwert. Bevorzugt den Live-Zustand; ist der Sensor gerade
        unavailable/unknown (z.B. Funk-Zaehler kurz offline), wird der
        zuletzt aufgezeichnete Statistik-'state' verwendet, statt alle
        abgeleiteten Sensoren auf 'unbekannt' fallen zu lassen."""
        state = self.hass.states.get(sensor_id)
        live = _f(state.state) if state else None
        if live is not None:
            return live
        _sum, last_state = await _get_latest_sum(self.hass, sensor_id)
        return last_state

    async def _get_aussen_offset(
        self, entity_id: str, beginn: date
    ) -> tuple[float | None, float | None]:
        """(sum, state) eines Aussenzaehlers zum Vertragsbeginn (je Sensor einmal, dann gecacht)."""
        cached = self._aussen_offsets.get(entity_id)
        if cached is not None and cached[0] == beginn:
            return cached[1], cached[2]
        sum_val, state_val = await _get_historic_value(self.hass, entity_id, beginn)
        if sum_val is not None:
            self._aussen_offsets[entity_id] = (beginn, sum_val, state_val)
        return sum_val, state_val

    async def _aussenzaehler(
        self,
        zaehler_liste: list[dict[str, Any]],
        beginn: date | None,
        verbrauch_bisher: float | None,
        hauptsensor: str | None,
        frischwasserpreis: float | None,
        gesamtpreis: float | None,
    ) -> dict[str, Any]:
        """Aussenzaehler (Garten, Pool, ...) eines Wasservertrags: ihr Verbrauch steckt im Hauptzaehler,
        ist aber nicht abwasserpflichtig. Rechnet je Zaehler Verbrauch und Kosten und gibt zurueck, welcher
        durchschnittliche Preis je Einheit des Hauptzaehlers daraus folgt (`preis`: None = unveraendert)."""
        ergebnis: dict[str, Any] = {
            "liste": [],
            "garten_verbrauch": None,
            "garten_kosten": None,
            "abwasserpflichtig": None,
            "abwasser_kosten": None,
            "preis": None,
        }
        haupt_einheit = _wasser_einheit(self.hass, hauptsensor)
        verbrauch_summe = 0.0
        for zaehler in zaehler_liste:
            sensor = zaehler.get("sensor")
            start = _f(zaehler.get("start_wert"))
            verbrauch = await self._verbrauch_bisher_fuer_sensor(
                sensor, start, beginn, self._get_aussen_offset
            )
            verbrauch = _in_einheit(verbrauch, _wasser_einheit(self.hass, sensor), haupt_einheit)
            if verbrauch is not None and verbrauch < 0:
                verbrauch = None
            ergebnis["liste"].append(
                {
                    "name": zaehler.get("name"),
                    "sensor": sensor,
                    "start_wert": start,
                    "preis": _f(zaehler.get("preis")),
                    "verbrauch": verbrauch,
                    "kosten": None,
                }
            )
            if verbrauch is not None:
                verbrauch_summe += verbrauch
        if verbrauch_bisher is None or verbrauch_bisher <= 0 or frischwasserpreis is None:
            return ergebnis
        # mehr als der Hauptzaehler gezaehlt hat kann nicht ausserhalb des Abwassers liegen
        anteil = min(1.0, verbrauch_bisher / verbrauch_summe) if verbrauch_summe > 0 else 0.0
        garten_kosten = 0.0
        for eintrag in ergebnis["liste"]:
            if eintrag["verbrauch"] is None:
                continue
            preis = eintrag["preis"] if eintrag["preis"] is not None else frischwasserpreis
            eintrag["kosten"] = round(eintrag["verbrauch"] * anteil * preis, 2)
            garten_kosten += eintrag["verbrauch"] * anteil * preis
        garten_verbrauch = verbrauch_summe * anteil
        abwasserpflichtig = verbrauch_bisher - garten_verbrauch
        voll = gesamtpreis if gesamtpreis is not None else frischwasserpreis
        ergebnis.update(
            {
                "garten_verbrauch": round(garten_verbrauch, 2),
                "garten_kosten": round(garten_kosten, 2),
                "abwasserpflichtig": round(abwasserpflichtig, 2),
                "abwasser_kosten": round(abwasserpflichtig * (voll - frischwasserpreis), 2),
                # Hauptzaehler-Verbrauch: der abwasserpflichtige Teil zum vollen Preis, der Rest zum Gartenpreis
                "preis": round((abwasserpflichtig * voll + garten_kosten) / verbrauch_bisher, 6)
                if verbrauch_summe > 0
                else None,
            }
        )
        return ergebnis

    async def _verbrauch_delta(
        self,
        sensor_id: str,
        beginn: date | None,
        aktuell_sum: float | None,
        offset_sum: float | None,
        aktuell_state: float | None,
        offset_state: float | None,
    ) -> float | None:
        """_pick_verbrauch_delta() mit Schutz gegen Brueche in der Summenreihe: Ein negativer
        Verbrauch ist bei einem Zaehler nicht moeglich und heisst, dass die 'sum'-Statistik
        zwischendurch neu (kleiner) angefangen hat -- z. B. weil der Sensor neu angelegt wurde.
        Dann wird der Verbrauch Zeile fuer Zeile aus der Statistik zusammengesetzt und der Bruch
        ueberbrueckt. Die Zahl der Brueche landet in den Daten (Attribut am Sensor
        "Verbrauch (Bisher)") und einmal als Warnung im Log."""
        faktor = await _einheit_faktor(self.hass, sensor_id)
        delta = _pick_verbrauch_delta(aktuell_sum, offset_sum, aktuell_state, offset_state, faktor)
        if delta is None or delta >= 0 or beginn is None:
            return delta
        live = self.hass.states.get(sensor_id)
        verbrauch, brueche = await _get_verbrauch_gestueckelt(
            self.hass, sensor_id, beginn, _f(live.state) if live else None
        )
        if verbrauch is None:
            # Ohne lesbare Zeilen lieber unbekannt als ein negativer Verbrauch
            return None
        brueche = max(brueche, 1)
        if not self._bruch_gemeldet:
            self._bruch_gemeldet = True
            _LOGGER.warning(
                "Tariffy '%s': Die Statistik von %s hat %d Bruch/Brueche (die Summe faellt). "
                "Verbrauch wird Zeile fuer Zeile berechnet: %.3f statt %.3f. Dauerhaft beheben: "
                "Entwicklerwerkzeuge > Statistik > Summe anpassen.",
                self.entry.title, sensor_id, brueche, verbrauch * faktor, delta,
            )
        self._statistik_brueche += brueche
        return round(verbrauch * faktor, 2)

    def _statistik_brueche_melden(self) -> int:
        """Zahl der Brueche dieses Updates; ohne Bruch darf ein spaeterer wieder ins Log."""
        if not self._statistik_brueche:
            self._bruch_gemeldet = False
        return self._statistik_brueche

    async def _verbrauch_bisher_fuer_sensor(
        self,
        sensor_id: str | None,
        manueller_start_wert: float | None,
        beginn: date | None,
        offset_getter: Callable[[str, date], Any],
    ) -> float | None:
        """Verbrauch seit Vertragsbeginn fuer EIN Register (Hoch- oder
        Niedertarif-Sensor beim Zweizaehlertarif) — dieselbe Logik wie der
        Hochtarif/Einzelzaehler-Block in _async_update_data() (manueller
        Override hat Vorrang, sonst reset-sichere 'sum'-Statistik mit
        State-Delta-Absicherung, siehe _pick_verbrauch_delta()), nur als
        wiederverwendbare Methode fuer das zweite Register. `offset_getter`
        ist _get_verbrauch_offset oder _get_verbrauch_offset_nt, je nach
        Register."""
        if not sensor_id or beginn is None:
            return None
        if manueller_start_wert is not None:
            aktuell = await self._aktueller_zaehlerstand(sensor_id)
            if aktuell is None:
                return None
            if aktuell >= manueller_start_wert:
                return round((aktuell - manueller_start_wert) * await _einheit_faktor(self.hass, sensor_id), 2)
            # Zaehler kleiner als der Anfangsstand: der Zaehler wurde getauscht (oder der Sensor zeigt nicht den
            # Zaehlerstand). Ein negativer Verbrauch ist unmoeglich; die Statistik rechnet weiter.
            self._startwert_zu_hoch = True

        aktuell_sum, aktuell_state = await _get_latest_sum(self.hass, sensor_id)
        live_state = self.hass.states.get(sensor_id)
        live_val = _f(live_state.state) if live_state else None
        if aktuell_sum is None:
            aktuell_sum = live_val
        if live_val is not None:
            aktuell_state = live_val
        if aktuell_sum is None:
            return None
        offset_sum, offset_state = await offset_getter(sensor_id, beginn)
        return await self._verbrauch_delta(
            sensor_id, beginn, aktuell_sum, offset_sum, aktuell_state, offset_state
        )

    # ------------------------------------------------------- Schlussablesung
    async def _schluss_register(
        self,
        sensor_id: str,
        stand: float,
        start_wert: float | None,
        beginn: date,
        offset_getter: Callable[[str, date], Any],
    ) -> tuple[float | None, str | None]:
        """Verbrauch EINES Registers von Vertragsbeginn bis zum gemeldeten Stand und wie er ermittelt wurde.

        Wie der Anbieter: gemeldeter Stand minus Anfangsstand (der eingetragene oder der rohe Stand der Statistik am
        Vertragsbeginn). Liegt der gemeldete Stand darunter (Zaehlertausch in der Laufzeit), dann: Verbrauch bis heute
        minus das, was der Zaehler seit der Ablesung gezaehlt hat."""
        faktor = await _einheit_faktor(self.hass, sensor_id)
        start = start_wert
        if start is None:
            _sum, start = await offset_getter(sensor_id, beginn)
        if start is not None and stand >= start:
            return round((stand - start) * faktor, 2), "anfangsstand"
        bisher = await self._verbrauch_bisher_fuer_sensor(sensor_id, start_wert, beginn, offset_getter)
        aktuell = await self._aktueller_zaehlerstand(sensor_id)
        if bisher is not None and aktuell is not None and aktuell >= stand:
            return round(max(0.0, bisher - (aktuell - stand) * faktor), 2), "seit_ablesung"
        return None, None

    async def _schluss_verbrauch(self, data: dict[str, Any]) -> dict[str, Any] | None:
        """Verbrauch von Vertragsbeginn bis zur Schlussablesung (je Register und zusammen), oder None ohne Ablesung.
        Haengt nur an den Vertragsdaten, damit auch der Wechsel im ersten Update nach einem Start ihn bekommt."""
        ablesung = schluss_mod.lesen(data)
        sensor = data.get(CONF_VERBRAUCH_SENSOR)
        beginn = _parse_date(data.get(CONF_BEGINN))
        if ablesung is None or not sensor or beginn is None or data.get(CONF_SPARTE) not in METERED_SPARTEN:
            return None
        ht, methode = await self._schluss_register(
            sensor, ablesung["zaehlerstand"], _f(data.get(CONF_VERBRAUCH_START_WERT)), beginn,
            self._get_verbrauch_offset,
        )
        nt: float | None = None
        sensor_nt = data.get(CONF_VERBRAUCH_SENSOR_NT) if schluss_mod.zweizaehler(data) else None
        if sensor_nt and ablesung["zaehlerstand_nt"] is not None:
            nt, methode_nt = await self._schluss_register(
                sensor_nt, ablesung["zaehlerstand_nt"], _f(data.get(CONF_VERBRAUCH_START_WERT_NT)), beginn,
                self._get_verbrauch_offset_nt,
            )
            if methode_nt == "seit_ablesung":
                methode = methode_nt
            if nt is None:
                ht = None
        return {
            "ablesung": ablesung,
            "verbrauch_ht": ht if sensor_nt else None,
            "verbrauch_nt": nt,
            "verbrauch": round(ht + (nt or 0.0), 2) if ht is not None else None,
            "methode": methode if ht is not None else None,
        }

    async def _schluss_stand_statistik(self, sensor_id: str | None, tag: date) -> float | None:
        """Roher Zaehlerstand am Ende von `tag` laut Statistik (heute: der aktuelle Stand), als Vorschlag und zum
        Vergleich mit dem gemeldeten Stand."""
        if not sensor_id:
            return None
        if tag >= dt_util.now().date():
            return await self._aktueller_zaehlerstand(sensor_id)
        _sum, state = await _get_historic_value(self.hass, sensor_id, tag + timedelta(days=1))
        return state

    async def _monatswerte(
        self, sensoren: list[str], heute: date
    ) -> dict[tuple[int, int], float]:
        """Vollstaendige Monatsverbraeuche {(jahr, monat): menge} der Zaehler aus der
        Langzeitstatistik (bis drei Jahre zurueck, ohne den laufenden Monat und ohne den ersten
        Monat eines Zaehlers, der meist nur teilweise erfasst ist). Einmal pro Tag gelesen."""
        schluessel = (tuple(sensoren), heute)
        if self._monatswerte_cache and self._monatswerte_cache[0] == schluessel:
            return self._monatswerte_cache[1]
        ergebnis: dict[tuple[int, int], float] = {}
        try:
            from homeassistant.components.recorder import get_instance
            from homeassistant.components.recorder.statistics import statistics_during_period

            tz = dt_util.get_default_time_zone()
            erster = date(heute.year - 3, heute.month, 1)
            start_dt = datetime.combine(erster, datetime.min.time()).replace(tzinfo=tz)
            ende_dt = datetime.combine(date(heute.year, heute.month, 1), datetime.min.time()).replace(tzinfo=tz)
            stats = await get_instance(self.hass).async_add_executor_job(
                lambda: statistics_during_period(
                    self.hass, start_dt, ende_dt, statistic_ids=set(sensoren),
                    period="month", units={}, types={"change"},
                )
            )
            je_sensor: list[dict[tuple[int, int], float]] = []
            for sensor in sensoren:
                werte: dict[tuple[int, int], float] = {}
                for eintrag in stats.get(sensor, []) or []:
                    start = eintrag.get("start")
                    menge = eintrag.get("change")
                    if start is None or menge is None:
                        continue
                    zeit = (
                        datetime.fromtimestamp(float(start), tz)
                        if isinstance(start, (int, float))
                        else dt_util.as_local(start)
                    )
                    if (zeit.year, zeit.month) >= (heute.year, heute.month):
                        continue  # laufender Monat: noch unvollstaendig (HA liefert ihn mit)
                    werte[(zeit.year, zeit.month)] = float(menge)
                if werte:
                    erster_monat = min(werte)
                    if erster_monat > (erster.year, erster.month):
                        del werte[erster_monat]  # Beginn der Aufzeichnung: Monat unvollstaendig
                je_sensor.append(werte)
            if je_sensor and all(je_sensor):
                gemeinsam = set.intersection(*(set(w) for w in je_sensor))
                ergebnis = {monat: sum(w[monat] for w in je_sensor) for monat in gemeinsam}
        except Exception as err:  # noqa: BLE001 - Prognose faellt dann auf das Standardprofil zurueck
            _LOGGER.debug("Tariffy: Monatswerte fuer %s nicht lesbar: %s", sensoren, err)
        self._monatswerte_cache = (schluessel, ergebnis)
        return ergebnis

    async def _rest_prognose(
        self,
        data: dict[str, Any],
        sparte: str,
        beginn: date,
        heute: date,
        vertrag_ende: date,
        verbrauch_bisher: float,
    ) -> tuple[list[tuple[date, date, float]] | None, str]:
        """Restverbrauch von heute bis Vertragsende je Kalendermonat nach der eingestellten
        Methode, und die tatsaechlich genutzte Methode ("saisonal", "standardprofil",
        "letzte_30_tage", "durchschnitt"). Faellt eine Methode mangels Daten aus, rechnet die
        naechst einfachere (saisonal -> Standardprofil, letzte 30 Tage -> Durchschnitt)."""
        methode = data.get(CONF_PROGNOSE) or PROGNOSE_DURCHSCHNITT
        sensoren = [s for s in (data.get(CONF_VERBRAUCH_SENSOR),) if s]
        if sparte == SPARTE_ELECTRICITY_HT_NT and data.get(CONF_VERBRAUCH_SENSOR_NT):
            sensoren.append(data[CONF_VERBRAUCH_SENSOR_NT])
        if heute >= vertrag_ende:
            return [], methode

        if methode == PROGNOSE_SAISONAL:
            profil = _monatsprofil_aus_statistik(await self._monatswerte(sensoren, heute)) if sensoren else {}
            abschnitte = _prognose_abschnitte(profil, beginn, heute, vertrag_ende, verbrauch_bisher)
            if abschnitte is not None:
                return abschnitte, PROGNOSE_SAISONAL
            abschnitte = _prognose_abschnitte(
                _standardprofil(sparte), beginn, heute, vertrag_ende, verbrauch_bisher
            )
            return abschnitte, "standardprofil"

        if methode == PROGNOSE_LETZTE_30 and sensoren and (heute - beginn).days >= 30:
            stichtag = heute - timedelta(days=30)
            summe: float | None = 0.0
            for sensor in sensoren:
                cache: dict[str, tuple[float, float | None]] = {}

                async def _offset(entity_id: str, at_date: date, _cache=cache):
                    if entity_id not in _cache:
                        werte = await _get_historic_value(self.hass, entity_id, at_date)
                        if werte[0] is None:
                            return werte
                        _cache[entity_id] = werte
                    return _cache[entity_id]

                teil = await self._verbrauch_bisher_fuer_sensor(sensor, None, stichtag, _offset)
                if teil is None:
                    summe = None
                    break
                summe += teil
            if summe is not None and summe >= 0:
                pro_tag = summe / 30
                return [
                    (von, bis, pro_tag * (bis - von).days)
                    for von, bis, _ in _prognose_abschnitte(
                        {m: 1.0 for m in range(1, 13)}, beginn, heute, vertrag_ende, 1.0
                    ) or []
                ], PROGNOSE_LETZTE_30

        # Durchschnitt seit Vertragsbeginn (linear), auch als Rueckfall
        tage = max(1, (heute - beginn).days)
        return [
            (von, bis, verbrauch_bisher / tage * (bis - von).days)
            for von, bis, _ in _prognose_abschnitte(
                {m: 1.0 for m in range(1, 13)}, beginn, heute, vertrag_ende, 1.0
            ) or []
        ], PROGNOSE_DURCHSCHNITT

    async def _get_preis_offset(
        self, entity_id: str, stichtag: date
    ) -> tuple[float | None, float | None]:
        """(sum, state) des Zaehlers am Stichtag einer Preisaenderung (gecacht)."""
        if stichtag in self._preis_offsets:
            return self._preis_offsets[stichtag]
        sum_val, state_val = await _get_historic_value(self.hass, entity_id, stichtag)
        if sum_val is not None:
            self._preis_offsets[stichtag] = (sum_val, state_val)
        return sum_val, state_val

    async def _verbrauch_grenzen(
        self,
        segmente: list[dict[str, Any]],
        beginn: date,
        heute: date,
        verbrauch_bisher: float,
        sensor_id: str | None,
    ) -> list[float]:
        """Kumulierter Verbrauch seit Vertragsbeginn zu Beginn jedes bisherigen Abschnitts, plus
        der Verbrauch bis heute als letzter Wert. Der Verbrauch ab einem Stichtag kommt aus der
        Langzeitstatistik (oder aus dem eingetragenen Zaehlerstand am Stichtag); fehlt beides,
        wird der Verbrauch zeitanteilig aufgeteilt."""
        grenzen = [0.0]
        tage_gesamt = max(1, (heute - beginn).days)
        for segment in segmente[1:]:
            stichtag = segment["von"]
            if stichtag > heute:
                break
            seit: float | None = None
            if sensor_id:
                seit = await self._verbrauch_bisher_fuer_sensor(
                    sensor_id, segment.get("zaehlerstand"), stichtag, self._get_preis_offset
                )
            if seit is not None:
                bis_stichtag = verbrauch_bisher - seit
            else:
                bis_stichtag = verbrauch_bisher * (stichtag - beginn).days / tage_gesamt
            grenzen.append(min(max(bis_stichtag, grenzen[-1]), verbrauch_bisher))
        grenzen.append(verbrauch_bisher)
        return grenzen

    def _log_verbrauch_status(
        self, sensor_id: str, verbrauch_bisher: float | None, diag: dict[str, Any]
    ) -> None:
        """Merkt sich, wie der Verbrauch ermittelt wurde, und schreibt genau
        eine Zeile ins Log, wenn er unbekannt wird (und eine, wenn er wieder
        da ist) -- ohne dass der Nutzer die Debug-Protokollierung einschalten
        muss. Kein Log bei jedem Update, damit das Protokoll nicht volllaeuft."""
        self.verbrauch_diag = {
            **diag,
            "sensor": sensor_id,
            "zeitpunkt": dt_util.now().isoformat(),
        }
        unbekannt = verbrauch_bisher is None
        if unbekannt and not self._verbrauch_war_unbekannt:
            _LOGGER.warning(
                "Tariffy '%s': Verbrauch bisher ist unbekannt (Sensor %s). Details: %s",
                self.entry.title, sensor_id, diag,
            )
        elif not unbekannt and self._verbrauch_war_unbekannt:
            _LOGGER.info(
                "Tariffy '%s': Verbrauch bisher ist wieder bekannt (%s).",
                self.entry.title, verbrauch_bisher,
            )
        self._verbrauch_war_unbekannt = unbekannt

    # --------------------------------------------------------------- Update
    async def _verbrauch_letzte_laufzeit_jetzt(self) -> float | None:
        """Verbrauch der (noch) laufenden Laufzeit bis jetzt, zum Einfrieren
        beim Wechsel — automatisch wie manuell identisch berechnet. Beim
        Zweizaehlertarif wird Hoch- + Niedertarif-Register kombiniert."""
        sensor_id = self.entry.data.get(CONF_VERBRAUCH_SENSOR)
        if not sensor_id:
            return None
        beginn = _parse_date(self.entry.data.get(CONF_BEGINN))
        start_wert = _f(self.entry.data.get(CONF_VERBRAUCH_START_WERT))
        if start_wert is not None:
            # Eingetragener oder aus der Schlussablesung uebernommener Anfangsstand: wie im Update
            # "aktueller Zaehlerstand minus Anfangsstand" (bei einem Zaehlertausch die Statistik).
            if beginn is None:
                return None
            ht = await self._verbrauch_bisher_fuer_sensor(
                sensor_id, start_wert, beginn, self._get_verbrauch_offset
            )
            if self.entry.data.get(CONF_SPARTE) != SPARTE_ELECTRICITY_HT_NT:
                return ht
            nt = await self._verbrauch_bisher_fuer_sensor(
                self.entry.data.get(CONF_VERBRAUCH_SENSOR_NT),
                _f(self.entry.data.get(CONF_VERBRAUCH_START_WERT_NT)),
                beginn,
                self._get_verbrauch_offset_nt,
            )
            if ht is None and nt is None:
                return None
            return round((ht or 0.0) + (nt or 0.0), 2)
        if self._verbrauch_offset is None:
            # Cold start: the switch can fall into the very first refresh after
            # a Home Assistant start, before the contract-start meter value was
            # cached. Read it now, as the regular update does.
            if beginn is None:
                return None
            await self._get_verbrauch_offset(sensor_id, beginn)
            if self._verbrauch_offset is None:
                return None
        aktuell_sum, aktuell_state = await _get_latest_sum(self.hass, sensor_id)
        if aktuell_sum is None:
            state = self.hass.states.get(sensor_id)
            aktuell_sum = _f(state.state) if state else None
            aktuell_state = aktuell_sum
        if aktuell_sum is None:
            return None
        verbrauch_ht = await self._verbrauch_delta(
            sensor_id, beginn, aktuell_sum, self._verbrauch_offset, aktuell_state,
            self._verbrauch_offset_state,
        )
        if self.entry.data.get(CONF_SPARTE) != SPARTE_ELECTRICITY_HT_NT:
            return verbrauch_ht

        sensor_id_nt = self.entry.data.get(CONF_VERBRAUCH_SENSOR_NT)
        if (
            sensor_id_nt
            and self._verbrauch_offset_nt is None
            and beginn is not None
            and _f(self.entry.data.get(CONF_VERBRAUCH_START_WERT_NT)) is None
        ):
            await self._get_verbrauch_offset_nt(sensor_id_nt, beginn)
        if not sensor_id_nt or self._verbrauch_offset_nt is None:
            return verbrauch_ht
        aktuell_sum_nt, aktuell_state_nt = await _get_latest_sum(self.hass, sensor_id_nt)
        if aktuell_sum_nt is None:
            state_nt = self.hass.states.get(sensor_id_nt)
            aktuell_sum_nt = _f(state_nt.state) if state_nt else None
            aktuell_state_nt = aktuell_sum_nt
        if aktuell_sum_nt is None:
            return verbrauch_ht
        verbrauch_nt = await self._verbrauch_delta(
            sensor_id_nt, beginn, aktuell_sum_nt, self._verbrauch_offset_nt, aktuell_state_nt,
            self._verbrauch_offset_state_nt,
        )
        if verbrauch_ht is None and verbrauch_nt is None:
            return None
        return round((verbrauch_ht or 0.0) + (verbrauch_nt or 0.0), 2)

    async def _async_update_data(self) -> dict[str, Any]:
        heute = dt_util.now().date()
        self._statistik_brueche = 0
        self._startwert_zu_hoch = False

        nxt = dict(self.entry.options)
        wechsel = _parse_date(nxt.get(NEXT_PREFIX + CONF_BEGINN)) if nxt else None
        if wechsel is not None and wechsel <= heute:
            # Verbrauch der letzten Laufzeit vor dem Wechsel einfrieren
            _vll = await self._verbrauch_letzte_laufzeit_jetzt()
            self._switch_now(_vll, await self._schluss_verbrauch(dict(self.entry.data)))
            nxt = {}

        data = dict(self.entry.data)

        # Dokumente fuer einen Folgevertrag, dessen Plan verworfen wurde: die Verweise gehen mit dem Plan
        if CONF_DOKUMENTE_FOLGE in data and not dokumente_mod.folge_geplant(self.entry):
            _LOGGER.info("Tariffy '%s': Plan verworfen, Dokument-Verweise des Folgevertrags entfernt", self.entry.title)
            data.pop(CONF_DOKUMENTE_FOLGE)
            self.hass.config_entries.async_update_entry(self.entry, data=data)

        # Rueckwaertskompatibilitaet: alte Sparten-Werte migrieren
        if data.get(CONF_SPARTE) in SPARTEN_MIGRATION:
            migrated_sparte = SPARTEN_MIGRATION[data[CONF_SPARTE]]
            _LOGGER.debug(
                "Tariffy '%s': Sparte migriert von '%s' zu '%s'",
                self.entry.title, data[CONF_SPARTE], migrated_sparte,
            )
            data = {**data, CONF_SPARTE: migrated_sparte}
            # Entry dauerhaft aktualisieren
            self.hass.config_entries.async_update_entry(
                self.entry, data=data
            )

        ende = _parse_date(data.get(CONF_ENDE))
        beginn = _parse_date(data.get(CONF_BEGINN))
        # Kredit / Finanzierung: Tilgungsplan; das Ende ergibt sich aus Beginn und Laufzeit
        ist_kredit = data.get(CONF_SPARTE) == SPARTE_LOAN
        kredit: dict[str, Any] = loan.berechne(data, heute) if ist_kredit else {}
        if ist_kredit and kredit.get("ende") is not None:
            ende = kredit["ende"]
        restlaufzeit = (ende - heute).days if ende is not None else None
        laufzeit_monate = (ende - beginn).days / 30.44 if (beginn and ende) else 12.0

        arbeitspreis = _f(data.get(CONF_ARBEITSPREIS))

        # ---- Dynamischer Tarif (Boersen-/Spotpreis, z.B. Tibber/aWATTar) ----
        # Der Arbeitspreis wird hier durch den Statistik-Mittelwert des
        # referenzierten Preissensors (+ fester Aufschlag) ueber den
        # bisherigen Vertragszeitraum ERSETZT — alle nachfolgenden Formeln
        # (kosten_bisher, geschaetzte_kosten_real, abschlag_anpassung_empfohlen,
        # jahreskosten, ...) bleiben dadurch unveraendert und rechnen einfach
        # mit dem effektiven Durchschnittspreis statt einem fixen Wert.
        # Liegt (noch) keine Statistik vor, bleibt der manuell eingegebene
        # arbeitspreis als Fallback erhalten.
        arbeitspreis_sensor = data.get(CONF_ARBEITSPREIS_SENSOR)
        arbeitspreis_aufschlag = _f(data.get(CONF_ARBEITSPREIS_AUFSCHLAG)) or 0.0
        arbeitspreis_aktuell: float | None = None
        if arbeitspreis_sensor:
            state = self.hass.states.get(arbeitspreis_sensor)
            live = _f(state.state) if state else None
            if live is not None:
                arbeitspreis_aktuell = round(live + arbeitspreis_aufschlag, 6)
            if beginn is not None:
                tz = dt_util.get_default_time_zone()
                start_dt = datetime.combine(beginn, datetime.min.time()).replace(tzinfo=tz)
                avg = await _get_average_price(
                    self.hass, arbeitspreis_sensor, start_dt, dt_util.now()
                )
                if avg is not None:
                    arbeitspreis = round(avg + arbeitspreis_aufschlag, 6)

        grundpreis = _f(data.get(CONF_GRUNDPREIS))
        abschlag = _f(data.get(CONF_ABSCHLAG))

        # ---- Preisaenderungen im laufenden Vertrag (nur Strom/Gas, fester Arbeitspreis) ----
        # Ab hier sind arbeitspreis/grundpreis/abschlag die heute gueltigen Werte. Die Summen
        # ueber die Laufzeit (Abschlaege, Kosten, Prognose) rechnet weiter unten der Block
        # "Preisaenderungen: Summen je Abschnitt" je Abschnitt mit dessen Preisen.
        preis_segmente: list[dict[str, Any]] = []
        if (
            data.get(CONF_SPARTE) in (*PREISAENDERUNG_SPARTEN, *PREISAENDERUNG_PAUSCHAL_SPARTEN)
            and data.get(CONF_PREISAENDERUNGEN)
            and beginn is not None
            and not arbeitspreis_sensor
        ):
            preis_segmente = _preis_segmente(data, beginn)
            if len(preis_segmente) > 1:
                gueltig = _segment_am(preis_segmente, heute)
                arbeitspreis = gueltig["arbeitspreis"]
                grundpreis = gueltig["grundpreis"]
                abschlag = gueltig["abschlag"]
            else:
                preis_segmente = []
        naechste_preisaenderung = next(
            (s["von"] for s in preis_segmente if s["von"] > heute), None
        )

        verbrauch = _f(data.get(CONF_JAHRESVERBRAUCH))
        brennwert = _f(data.get(CONF_BRENNWERT))
        zustandszahl = _f(data.get(CONF_ZUSTANDSZAHL))
        sparte = data.get(CONF_SPARTE)

        # Gasverbrauch -> kWh (einheitenabhängig)
        gas_einheit = data.get(CONF_GAS_EINHEIT, "m³")
        # Faktor des gemessenen Verbrauchs zu kWh (nach der Einheit des Zaehlers); der Jahresverbrauch unten steht
        # dagegen in der Einheit des Vertrags
        gas_faktor = await _gas_faktor(self.hass, data)
        # Wasser direkt in Einheit (keine kWh-Umrechnung nötig)
        if sparte == WASSER_SPARTE:
            verbrauch_kwh = verbrauch  # bleibt in Wasser-Einheit (m³, L, gal, …)
        elif sparte == GAS_SPARTE:
            if gas_einheit in GAS_KWH_FAKTOR:
                verbrauch_kwh = (
                    round(verbrauch * GAS_KWH_FAKTOR[gas_einheit], 1)
                    if verbrauch else None
                )
            else:
                # m³, CCF, ft³ → brauchen Brennwert × Zustandszahl
                verbrauch_kwh = (
                    round(verbrauch * brennwert * (zustandszahl or 1.0), 1)
                    if (verbrauch and brennwert)
                    else None
                )
        else:
            verbrauch_kwh = verbrauch

        # Währung aus HA-Konfiguration (ISO-4217-Code, z.B. "EUR")
        currency = self.hass.config.currency or "EUR"

        # Wasser: Abwasser-Berechnung je nach Typ
        arbeitspreis_abwasser_raw = _f(data.get(CONF_ARBEITSPREIS_ABWASSER))
        abwasser_typ = data.get(CONF_ABWASSER_TYP, ABWASSER_TYP_PREIS)
        wasser_einheit = data.get(CONF_WASSER_EINHEIT, "m³")
        arbeitspreis_abwasser = arbeitspreis_abwasser_raw
        arbeitspreis_gesamt_wasser: float | None = None
        abwasser_pauschal_monat: float | None = None

        if sparte == WASSER_SPARTE and arbeitspreis is not None:
            if abwasser_typ == ABWASSER_TYP_PREIS and arbeitspreis_abwasser_raw is not None:
                # Fixer Preis/Einheit (DE/AT/CH): einfach addieren
                arbeitspreis_gesamt_wasser = round(arbeitspreis + arbeitspreis_abwasser_raw, 6)

            elif abwasser_typ == ABWASSER_TYP_PROZENT and arbeitspreis_abwasser_raw is not None:
                # % des Frischwasserpreises (US/UK/AU)
                # arbeitspreis_abwasser_raw = Prozentsatz (z.B. 80 = 80%)
                abwasser_preis_berechnet = round(arbeitspreis * arbeitspreis_abwasser_raw / 100, 6)
                arbeitspreis_gesamt_wasser = round(arbeitspreis + abwasser_preis_berechnet, 6)
                arbeitspreis_abwasser = abwasser_preis_berechnet  # für Sensor-Anzeige

            elif abwasser_typ == ABWASSER_TYP_PAUSCHAL and arbeitspreis_abwasser_raw is not None:
                # Pauschal pro Monat (FR/BE)
                abwasser_pauschal_monat = arbeitspreis_abwasser_raw
                arbeitspreis_gesamt_wasser = arbeitspreis  # Arbeitspreis bleibt gleich

        abschlagssumme = round(abschlag * laufzeit_monate, 2) if abschlag is not None else None

        # Niederschlagswassergebuehr (Wasser): versiegelte Flaeche x Gebuehr je m² und Jahr, als
        # fester Monatsbetrag zusaetzlich zum Grundpreis in allen Kostenrechnungen
        niederschlag_jahr: float | None = None
        niederschlag_monat = 0.0
        if sparte == WASSER_SPARTE:
            flaeche = _f(data.get(CONF_NIEDERSCHLAG_FLAECHE))
            gebuehr = _f(data.get(CONF_NIEDERSCHLAG_GEBUEHR))
            if flaeche and gebuehr:
                niederschlag_jahr = round(flaeche * gebuehr, 2)
                niederschlag_monat = flaeche * gebuehr / 12

        # Jahreswerte und Zahlweise (nur Anzeige im Panel, keine neuen Sensoren): `abschlag` ist
        # immer der Betrag pro Monat, die Zahlweise sagt nur, wie er bezahlt wird.
        zahlweise = data.get(CONF_ZAHLWEISE)
        if zahlweise not in ZAHLWEISE_MONATE:
            zahlweise = DEFAULT_ZAHLWEISE
        abschlag_jahr = round(abschlag * 12, 2) if abschlag is not None else None
        abschlag_je_zahlung = (
            round(abschlag * ZAHLWEISE_MONATE[zahlweise], 2) if abschlag is not None else None
        )
        kosten_jahr = (
            round((abschlag + (grundpreis or 0) + niederschlag_monat) * 12, 2) if abschlag is not None else None
        )

        # Bis heute faellige Abschlaege. Bei Pauschalvertraegen (Internet, Mobilfunk, ...)
        # sind das die Kosten bisher. Bewusst nur ein Datenwert, kein Sensor: bestehende
        # Installationen bekommen dadurch keine neuen Entitaeten.
        abschlag_bisher_gezahlt_wert: float | None = None
        naechste_zahlung: date | None = None
        if abschlag is not None and beginn is not None:
            if sparte not in METERED_SPARTEN:
                # Pauschalvertrag: gezaehlt werden die Abbuchungen (jede Rate am Tag der Zahlung, bei
                # monatlicher Zahlung also am Monatstag des Beginns), nicht ein tagesgenauer Anteil
                pauschal_segmente = (
                    _abschlag_segmente(preis_segmente, beginn, data) if preis_segmente else None
                )
                # Beginnt am Tag einer Abbuchung ein Folgevertrag, gehoert diese Abbuchung schon zu ihm: die laufende
                # Laufzeit zaehlt nur bis zum Tag davor, sonst stuende sie in beiden Laufzeiten
                # (uebernommen aus weskona/tariffy 1.33.3)
                ende_zahlungen = ende
                if wechsel is not None and wechsel > heute and (ende is None or ende >= wechsel):
                    ende_zahlungen = wechsel - timedelta(days=1)
                abschlag_bisher_gezahlt_wert, naechste_zahlung = _abschlag_nach_zahlungen(
                    abschlag, ZAHLWEISE_MONATE[zahlweise], beginn, ende_zahlungen, heute, data,
                    pauschal_segmente,
                )
                if pauschal_segmente:
                    # Beitragserhoehung: Summe ueber die Laufzeit je Abschnitt mit dessen Betrag
                    summe_laufzeit = _integral_monate(
                        pauschal_segmente, "abschlag", beginn, 0, laufzeit_monate
                    )
                    if summe_laufzeit is not None:
                        abschlagssumme = round(summe_laufzeit, 2)
                if zahlweise == DEFAULT_ZAHLWEISE:
                    naechste_zahlung = None  # bei monatlicher Zahlung gibt es dazu keine Anzeige
            else:
                monate_bisher = max(0, (heute - beginn).days) / 30.44
                if ende is not None:
                    monate_bisher = min(monate_bisher, laufzeit_monate)
                abschlag_bisher_gezahlt_wert = round(
                    _abschlag_bisher_gezahlt(abschlag, monate_bisher, beginn, data), 2
                )

        # ---- Echte Verbrauchsmessung via Sensor ----
        verbrauch_sensor = data.get(CONF_VERBRAUCH_SENSOR)
        verbrauch_bisher: float | None = None
        verbrauch_hochgerechnet: float | None = None
        prognose_real: float | None = None
        # Restverbrauch je Monat bis Vertragsende (Strom/Gas) und die dafuer genutzte Methode
        prognose_abschnitte: list[tuple[date, date, float]] | None = None
        prognose_methode: str | None = None
        # Kosten bis Vertragsende (Hochrechnung), fuer die Abschlagszahlungen weiter unten
        geschaetzt_gesamt: float | None = None
        # Grundpreis-Anteil (mit Niederschlagswasser) bisher und ueber die ganze Laufzeit, fuer die Statistik des Panels
        grundkosten_bisher: float | None = None
        grundkosten_gesamt: float | None = None
        abschlag_anpassung_empfohlen: float | None = None

        diag: dict[str, Any] = {}
        if verbrauch_sensor and beginn:
            manueller_start_wert = _f(data.get(CONF_VERBRAUCH_START_WERT))
            if manueller_start_wert is not None:
                # Manueller Override hat Vorrang vor der automatischen
                # LTS-Erkennung -- deckt den Fall ab, dass die Recorder-
                # Statistik des Sensors nicht bis zum Vertragsbeginn
                # zurueckreicht (z.B. nach einem Rename/Neuanlegen des
                # Sensors). WICHTIG: der Nutzer traegt hier den ECHTEN,
                # rohen Zaehlerstand ein -- das muss gegen den ECHTEN
                # aktuellen Zaehlerstand gerechnet werden, nicht gegen die
                # reset-sichere 'sum'-Statistik, deren Baseline ein
                # beliebiger, unbekannter Punkt in der Vergangenheit ist
                # (sum und roher Zustand unterscheiden sich sonst um genau
                # diese Baseline, was das Ergebnis unbrauchbar macht).
                _live = self.hass.states.get(verbrauch_sensor)
                aktuell = await self._aktueller_zaehlerstand(verbrauch_sensor)
                diag = {
                    "pfad": "manueller_startwert",
                    "startwert": manueller_start_wert,
                    "live_zustand": _live.state if _live else "fehlt",
                    "aktueller_zaehlerstand": aktuell,
                }
                if aktuell is not None and aktuell >= manueller_start_wert:
                    verbrauch_bisher = round(
                        (aktuell - manueller_start_wert) * await _einheit_faktor(self.hass, verbrauch_sensor), 2
                    )
                elif aktuell is not None:
                    # Zaehler kleiner als der Anfangsstand: getauscht (oder der Sensor zeigt nicht den
                    # Zaehlerstand). Statt eines negativen Verbrauchs rechnet die Statistik wie ohne Anfangsstand.
                    self._startwert_zu_hoch = True
                    diag["startwert_zu_hoch"] = True
                    manueller_start_wert = None
            if manueller_start_wert is None:
                # Aktuellen kumulierten Wert lesen (reset-sicher über 'sum', s.o.),
                # PLUS den dazugehoerigen rohen state -- als Absicherung gegen
                # Anomalien in der 'sum'-Statistik selbst (siehe
                # _pick_verbrauch_delta()). Fallback auf den rohen Live-Zustand,
                # falls die Statistik (noch) keinen Sum-Wert liefert (z.B.
                # brandneuer Sensor).
                aktuell_sum, aktuell_state = await _get_latest_sum(self.hass, verbrauch_sensor)
                live_state = self.hass.states.get(verbrauch_sensor)
                live_val = _f(live_state.state) if live_state else None
                if aktuell_sum is None:
                    aktuell_sum = live_val
                # Der aktuelle Live-Zustand ist praeziser/aktueller als der
                # ggf. etwas verzoegerte Statistik-state-Wert.
                if live_val is not None:
                    aktuell_state = live_val

                diag = {
                    **diag,
                    "pfad": "statistik",
                    "live_zustand": live_state.state if live_state else "fehlt",
                    "aktuell_sum": aktuell_sum,
                    "aktuell_state": aktuell_state,
                }
                if aktuell_sum is not None:
                    offset_sum, offset_state = await self._get_verbrauch_offset(verbrauch_sensor, beginn)
                    diag["offset_sum"] = offset_sum
                    diag["offset_state"] = offset_state
                    verbrauch_bisher = await self._verbrauch_delta(
                        verbrauch_sensor, beginn, aktuell_sum, offset_sum, aktuell_state, offset_state,
                    )
                    if self._statistik_brueche:
                        diag["statistik_brueche"] = self._statistik_brueche

                if verbrauch_bisher is None:
                    # LTS für Vertragsbeginn nicht verfügbar — Sensor bleibt unbekannt.
                    # Kein Fallback-Offset setzen: beim nächsten Refresh erneut abfragen.
                    _LOGGER.debug(
                        "Tariffy '%s': Kein LTS-Offset für %s am %s — "
                        "verbrauch_bisher unbekannt.",
                        self.entry.title, verbrauch_sensor, beginn,
                    )

        if verbrauch_sensor and beginn:
            diag["ergebnis"] = verbrauch_bisher
            self._log_verbrauch_status(verbrauch_sensor, verbrauch_bisher, diag)

        # ---- Ohne Zaehler: Verbrauch bisher aus dem Jahresverbrauch schaetzen ----
        # Damit rechnen Kosten bisher (Grund- und Arbeitspreis, Preisaenderungen), Saldo und
        # Prognose wie mit einem Zaehler, nur gekennzeichnet als geschaetzt. Nicht fuer
        # Zweizaehler, Staffeltarife und Aussenzaehler; sobald ein Sensor da ist, zaehlt er.
        verbrauch_geschaetzt = False
        jahresverbrauch_schaetzung = _f(data.get(CONF_JAHRESVERBRAUCH))
        if (
            verbrauch_bisher is None
            and not verbrauch_sensor
            and sparte in ("electricity", GAS_SPARTE, WASSER_SPARTE)
            and data.get(CONF_SCHAETZEN, True) is not False
            and jahresverbrauch_schaetzung
            and beginn is not None
            and heute >= beginn
            and _f(data.get(CONF_ARBEITSPREIS_NACHT)) is None
            and not data.get(CONF_TIERED)
            and not data.get(CONF_AUSSENZAEHLER)
        ):
            bis = min(heute, ende) if ende is not None else heute
            verbrauch_bisher = _geschaetzter_verbrauch(
                jahresverbrauch_schaetzung, sparte, data.get(CONF_PROGNOSE) == PROGNOSE_SAISONAL, beginn, bis
            )
            verbrauch_geschaetzt = True

        # ---- Zweizaehlertarif: Niedertarif-Register dazu addieren ----
        # verbrauch_bisher (oben) ist an dieser Stelle das Hochtarif-Register
        # (verbrauch_sensor wird beim Zweizaehlertarif implizit als HT
        # verwendet, siehe const.py). Wird zu einem kombinierten Wert
        # aufaddiert; arbeitspreis wird auf den gewichteten Durchschnitt
        # beider Register umgestellt, damit Hochrechnung/kosten_bisher/
        # Prognose/Abschlag-Empfehlung unten UNVERAENDERT weiterrechnen
        # koennen, einfach mit diesem effektiven Preis statt einem festen.
        verbrauch_bisher_ht: float | None = None
        verbrauch_bisher_nt: float | None = None
        arbeitspreis_nt = _f(data.get(CONF_ARBEITSPREIS_NT))
        arbeitspreis_ht = arbeitspreis  # unvermischter HT-Preis, fuer kosten_ht_bisher unten
        kosten_ht_bisher: float | None = None
        kosten_nt_bisher: float | None = None
        if sparte == SPARTE_ELECTRICITY_HT_NT:
            verbrauch_bisher_ht = verbrauch_bisher
            verbrauch_sensor_nt = data.get(CONF_VERBRAUCH_SENSOR_NT)
            manueller_start_wert_nt = _f(data.get(CONF_VERBRAUCH_START_WERT_NT))
            verbrauch_bisher_nt = await self._verbrauch_bisher_fuer_sensor(
                verbrauch_sensor_nt, manueller_start_wert_nt, beginn, self._get_verbrauch_offset_nt
            )
            if verbrauch_bisher_ht is not None and arbeitspreis_ht is not None:
                kosten_ht_bisher = round(verbrauch_bisher_ht * arbeitspreis_ht, 2)
            if verbrauch_bisher_nt is not None and arbeitspreis_nt is not None:
                kosten_nt_bisher = round(verbrauch_bisher_nt * arbeitspreis_nt, 2)
            if verbrauch_bisher_ht is not None or verbrauch_bisher_nt is not None:
                verbrauch_bisher = round((verbrauch_bisher_ht or 0.0) + (verbrauch_bisher_nt or 0.0), 2)
                if (
                    arbeitspreis is not None
                    and arbeitspreis_nt is not None
                    and verbrauch_bisher > 0
                ):
                    arbeitspreis = round(
                        (
                            (verbrauch_bisher_ht or 0.0) * arbeitspreis
                            + (verbrauch_bisher_nt or 0.0) * arbeitspreis_nt
                        )
                        / verbrauch_bisher,
                        6,
                    )

        aussen: dict[str, Any] = {}
        wasserpreis_voll: float | None = None  # nur mit Aussenzaehler: der volle Preis, ohne den Gartenanteil gewichtet
        if sparte == WASSER_SPARTE and data.get(CONF_AUSSENZAEHLER):
            aussen = await self._aussenzaehler(
                list(data[CONF_AUSSENZAEHLER]), beginn, verbrauch_bisher, verbrauch_sensor,
                arbeitspreis, arbeitspreis_gesamt_wasser,
            )
            if aussen["preis"] is not None:
                # der volle Preis (Frischwasser + Abwasser) bleibt fuer die Anzeige erhalten; wie beim
                # Zweizaehlertarif rechnet ab hier alles mit dem gewichteten Preis weiter
                wasserpreis_voll = arbeitspreis_gesamt_wasser
                arbeitspreis_gesamt_wasser = aussen["preis"]

        verbrauch_rollierend = False  # offener Vertrag ueber ein Jahr: Verbrauch der letzten 365 Tage
        if verbrauch_bisher is not None and verbrauch_bisher > 0:
            vergangene_tage = (heute - beginn).days
            if vergangene_tage > 0:
                # Hochrechnung auf die tatsächliche Vertragslaufzeit,
                # nicht auf ein festes Kalenderjahr — ein Vertrag kann
                # auch mitten im Jahr beginnen/enden.
                vertrag_gesamttage = (ende - beginn).days if ende is not None else 365
                # Der Verbrauch reicht bis jetzt. In den ersten Tagen einer Laufzeit zaehlt deshalb der laufende Tag
                # anteilig mit: nur ganze Tage zu teilen ueberschaetzt die Hochrechnung dort stark und laesst sie im
                # Lauf des Tages steigen. Danach bleibt es bei ganzen Tagen (uebernommen aus weskona/tariffy 1.33.3).
                tage_zaehler = float(vergangene_tage)
                if vergangene_tage <= HOCHRECHNUNG_ANFANG_TAGE:
                    jetzt_lokal = dt_util.now()
                    tage_zaehler += (
                        jetzt_lokal.hour * 3600 + jetzt_lokal.minute * 60 + jetzt_lokal.second
                    ) / 86400
                verbrauch_hochgerechnet = round(
                    verbrauch_bisher / tage_zaehler * vertrag_gesamttage, 1
                )
                # Strom/Gas: Restverbrauch nach der eingestellten Prognose-Methode (saisonal,
                # letzte 30 Tage oder Durchschnitt, siehe CONF_PROGNOSE)
                if sparte in ENERGIE_SPARTEN:
                    prognose_methode = PROGNOSE_DURCHSCHNITT
                if sparte in ENERGIE_SPARTEN and data.get(CONF_PROGNOSE) in (
                    PROGNOSE_SAISONAL, PROGNOSE_LETZTE_30
                ):
                    prognose_abschnitte, prognose_methode = await self._rest_prognose(
                        data, sparte, beginn, heute,
                        beginn + timedelta(days=vertrag_gesamttage), verbrauch_bisher,
                    )
                    if prognose_abschnitte is not None:
                        verbrauch_hochgerechnet = round(
                            verbrauch_bisher + sum(m for _, _, m in prognose_abschnitte), 1
                        )
                # Ein Vertrag ohne Ende, der laenger als ein Jahr laeuft, hat keine Laufzeit von 365 Tagen ab Beginn
                # mehr: dann zaehlt der echte Verbrauch der letzten 365 Tage (rollierendes Jahr); ohne Statistik bleibt
                # es bei der bisherigen Rechnung (uebernommen aus weskona/tariffy 1.33.3, #141 dort)
                if (
                    ende is None
                    and vergangene_tage > 365
                    and verbrauch_sensor
                    and sparte in (*ENERGIE_SPARTEN, WASSER_SPARTE)
                ):
                    sensoren_jahr = [verbrauch_sensor]
                    if sparte == SPARTE_ELECTRICITY_HT_NT and data.get(CONF_VERBRAUCH_SENSOR_NT):
                        sensoren_jahr.append(data[CONF_VERBRAUCH_SENSOR_NT])
                    jahr = await self._verbrauch_letzte_365_tage(sensoren_jahr, heute)
                    if jahr is not None:
                        verbrauch_hochgerechnet = jahr
                        verbrauch_rollierend = True
                # Bei Gas: m³ hochgerechnet → kWh
                if sparte == GAS_SPARTE:
                    verbrauch_kwh_real = round(verbrauch_hochgerechnet * gas_faktor, 1)
                else:
                    verbrauch_kwh_real = verbrauch_hochgerechnet

                ap_real = (
                    arbeitspreis_gesamt_wasser
                    if sparte == WASSER_SPARTE and arbeitspreis_gesamt_wasser is not None
                    else arbeitspreis
                )
                if ap_real is not None:
                    # verbrauch_kwh_real ist bereits auf die gesamte
                    # Vertragslaufzeit hochgerechnet (s.o.), braucht
                    # hier keinen weiteren laufzeit_faktor mehr.
                    geschaetzte_kosten_real = round(
                        verbrauch_kwh_real * ap_real
                        + ((grundpreis or 0) + niederschlag_monat) * laufzeit_monate,
                        2,
                    )
                    geschaetzt_gesamt = geschaetzte_kosten_real
                    grundkosten_gesamt = round(((grundpreis or 0) + niederschlag_monat) * laufzeit_monate, 2)
                    if abschlag is not None:
                        # Abschlaege ueber die gesamte Laufzeit: das, was bis
                        # heute wirklich gezahlt wurde (eine Abschlags-Aenderung
                        # zaehlt erst ab ihrem Datum, siehe
                        # _abschlag_bisher_gezahlt) plus der aktuelle Abschlag
                        # fuer die Restlaufzeit. Ohne Aenderung ergibt das genau
                        # abschlag x Laufzeit, wie bisher.
                        _monate_bisher = vergangene_tage / 30.44
                        abschlag_gesamt = round(
                            _abschlag_bisher_gezahlt(
                                abschlag, _monate_bisher, beginn, data
                            )
                            + abschlag * (laufzeit_monate - _monate_bisher),
                            2,
                        )
                        prognose_real = round(
                            abschlag_gesamt - geschaetzte_kosten_real, 2
                        )
                    # Abschlags-Anpassung fuer den REST des laufenden
                    # Vertrags: was muesste der Abschlag ab jetzt sein,
                    # um unter Beruecksichtigung des bereits gezahlten
                    # Abschlags bis Vertragsende exakt auszugleichen?
                    if abschlag is not None:
                        vergangene_monate_hier = vergangene_tage / 30.44
                        restlaufzeit_monate = laufzeit_monate - vergangene_monate_hier
                        if restlaufzeit_monate > 0:
                            abschlag_bisher_gezahlt = _abschlag_bisher_gezahlt(
                                abschlag, vergangene_monate_hier, beginn, data
                            )
                            abschlag_anpassung_empfohlen = round(
                                (geschaetzte_kosten_real - abschlag_bisher_gezahlt)
                                / restlaufzeit_monate,
                                2,
                            )

        # Restverbrauch je Monat bis Vertragsende (Heatmap und Monatskurve der Statistik im Panel)
        prognose_monate: list[dict[str, Any]] = []
        if verbrauch_hochgerechnet is not None and verbrauch_bisher is not None and beginn is not None and heute > beginn:
            _ende_pm = ende if ende is not None else beginn + timedelta(days=365)
            prognose_monate = _prognose_monate(
                prognose_abschnitte, heute, _ende_pm, max(0.0, verbrauch_hochgerechnet - verbrauch_bisher)
            )

        einmal_liste, einmal_gesamt, einmal_laufend = _einmal_summen(data, beginn, heute)

        # Tatsächliche Kosten bisher (auf Basis realer Messung)
        kosten_bisher: float | None = None
        guthaben_bisher: float | None = None
        if verbrauch_bisher is not None and beginn is not None:
            _vergangene_tage_kb = (heute - beginn).days
            if _vergangene_tage_kb >= 0:
                _vergangene_monate_kb = _vergangene_tage_kb / 30.44
                _vb_abr = verbrauch_bisher * gas_faktor
                _ap_kb = (
                    arbeitspreis_gesamt_wasser
                    if sparte == WASSER_SPARTE and arbeitspreis_gesamt_wasser is not None
                    else arbeitspreis
                )
                if _ap_kb is not None:
                    kosten_bisher = round(
                        _vb_abr * _ap_kb + ((grundpreis or 0) + niederschlag_monat) * _vergangene_monate_kb,
                        2,
                    )
                    grundkosten_bisher = round(((grundpreis or 0) + niederschlag_monat) * _vergangene_monate_kb, 2)
                    # Guthaben/Nachzahlung bisher: Abschlag, der bis heute
                    # tatsaechlich faellig war, gegen die echten Kosten bisher —
                    # anders als prognose_real KEINE Hochrechnung auf die
                    # gesamte Vertragslaufzeit, sondern der Stand von heute.
                    if abschlag is not None:
                        guthaben_bisher = round(
                            _abschlag_bisher_gezahlt(
                                abschlag, _vergangene_monate_kb, beginn, data
                            )
                            - kosten_bisher,
                            2,
                        )

        # ---- Preisaenderungen: Summen je Abschnitt ----
        # Mit Preisaenderungen im Vertrag rechnen Abschlaege, Grundpreis und Arbeitspreis je
        # Abschnitt mit dessen Werten; die einfachen Formeln oben (ein Preis fuer die ganze
        # Laufzeit) werden hier ersetzt. Ohne Preisaenderung bleibt alles wie oben.
        if preis_segmente and sparte in PREISAENDERUNG_SPARTEN:
            ab_segmente = _abschlag_segmente(preis_segmente, beginn, data)
            m_heute = max(0, (heute - beginn).days) / _MONAT_TAGE
            if abschlag is not None:
                abschlagssumme_neu = _integral_monate(ab_segmente, "abschlag", beginn, 0, laufzeit_monate)
                abschlagssumme = round(abschlagssumme_neu, 2) if abschlagssumme_neu is not None else None
                gezahlt = _integral_monate(
                    ab_segmente, "abschlag", beginn, 0, min(m_heute, laufzeit_monate)
                )
                abschlag_bisher_gezahlt_wert = round(gezahlt, 2) if gezahlt is not None else None
            kosten_bisher = None
            guthaben_bisher = None
            prognose_real = None
            abschlag_anpassung_empfohlen = None
            geschaetzt_gesamt = None
            grundkosten_bisher = None
            grundkosten_gesamt = None
            if verbrauch_bisher is not None and heute >= beginn:
                grenzen = await self._verbrauch_grenzen(
                    preis_segmente, beginn, heute, verbrauch_bisher, verbrauch_sensor
                )
                ap_kosten = _arbeitspreis_kosten(preis_segmente, grenzen, gas_faktor)
                gp_bisher = _integral_monate(preis_segmente, "grundpreis", beginn, 0, m_heute)
                if ap_kosten is not None:
                    kosten_bisher = round(ap_kosten + (gp_bisher or 0.0), 2)
                    grundkosten_bisher = round(gp_bisher or 0.0, 2)
                    ab_bisher = _integral_monate(ab_segmente, "abschlag", beginn, 0, m_heute)
                    if abschlag is not None and ab_bisher is not None:
                        guthaben_bisher = round(ab_bisher - kosten_bisher, 2)
                    # Prognose zum Vertragsende: bisherige Kosten plus der hochgerechnete
                    # Restverbrauch, je Abschnitt mit dessen Arbeitspreis
                    if verbrauch_hochgerechnet is not None and (heute - beginn).days > 0:
                        vertrag_ende = ende if ende is not None else beginn + timedelta(days=365)
                        if prognose_abschnitte is not None:
                            # je Monat verteilt: Wintermonate nach einer Preisaenderung zaehlen
                            # mit ihrem tatsaechlichen Anteil am Restverbrauch
                            rest_ap = _rest_arbeitspreis_kosten_abschnitte(
                                preis_segmente, prognose_abschnitte, gas_faktor
                            )
                        else:
                            rest_menge = max(0.0, verbrauch_hochgerechnet - verbrauch_bisher) * gas_faktor
                            rest_ap = _rest_arbeitspreis_kosten(preis_segmente, heute, vertrag_ende, rest_menge)
                        rest_gp = _integral_monate(
                            preis_segmente, "grundpreis", beginn, m_heute, laufzeit_monate
                        )
                        if rest_ap is not None:
                            geschaetzt = ap_kosten + (gp_bisher or 0.0) + rest_ap + (rest_gp or 0.0)
                            geschaetzt_gesamt = geschaetzt
                            grundkosten_gesamt = round((gp_bisher or 0.0) + (rest_gp or 0.0), 2)
                            ab_gesamt = _integral_monate(ab_segmente, "abschlag", beginn, 0, laufzeit_monate)
                            if abschlag is not None and ab_gesamt is not None:
                                prognose_real = round(ab_gesamt - geschaetzt, 2)
                            rest_monate = laufzeit_monate - m_heute
                            if abschlag is not None and ab_bisher is not None and rest_monate > 0:
                                abschlag_anpassung_empfohlen = round(
                                    (geschaetzt - ab_bisher) / rest_monate, 2
                                )

        # ---- Abschlaege als gebuchte Monatsraten (Strom/Gas mit "Erste Abschlagszahlung") ----
        # Statt tagesgenau ab Vertragsbeginn zaehlen die monatlichen Abbuchungen ab dem ersten
        # Abschlag: eine Rate zaehlt ab Beginn ihres Monats, mit dem dann gueltigen Abschlag
        # (Preisaenderungen und eine Abschlagsaenderung beim Bearbeiten eingeschlossen).
        erste_abschlag = _parse_date(data.get(CONF_ERSTE_ZAHLUNG))
        if (
            erste_abschlag is not None
            and sparte in ENERGIE_SPARTEN
            and beginn is not None
            and abschlag is not None
        ):
            basis_segmente = preis_segmente or [
                {"von": beginn, "arbeitspreis": None, "grundpreis": None,
                 "abschlag": _f(data.get(CONF_ABSCHLAG)), "zaehlerstand": None}
            ]
            vertrag_ende_z = ende if ende is not None else beginn + timedelta(days=365)
            bisher_z, gesamt_z, rest_z = _abschlag_zahlungen(
                _abschlag_segmente(basis_segmente, beginn, data), erste_abschlag, vertrag_ende_z, heute
            )
            abschlag_bisher_gezahlt_wert = bisher_z
            abschlagssumme = gesamt_z
            guthaben_bisher = round(bisher_z - kosten_bisher, 2) if kosten_bisher is not None else None
            if geschaetzt_gesamt is not None:
                prognose_real = round(gesamt_z - geschaetzt_gesamt, 2)
                abschlag_anpassung_empfohlen = (
                    round((geschaetzt_gesamt - bisher_z) / rest_z, 2) if rest_z > 0 else None
                )
            rest_zahlungen_bonus: int | None = rest_z
        else:
            rest_zahlungen_bonus = None

        # ---- Schlussablesung: der an den Anbieter gemeldete Zaehlerstand ----
        # Mit ihm rechnet der Anbieter die Schlussrechnung: Verbrauch bis zum gemeldeten Stand (je Abschnitt mit dessen
        # Arbeitspreis), Grundpreis und Abschlaege bis zum Vertragsende (ohne Ende: bis zum Ablesedatum). Das Ergebnis
        # ersetzt die Hochrechnung zum Vertragsende (prognose_real), denn es steht jetzt fest.
        schluss = await self._schluss_verbrauch(data)
        schluss_kosten: float | None = None
        schluss_grundkosten: float | None = None
        schluss_abschlaege: float | None = None
        schluss_hinweise: list[str] = []
        schluss_stand_statistik: float | None = None
        if schluss is not None and beginn is not None:
            ablesedatum: date = schluss["ablesung"]["datum"]
            schluss_stand_statistik = await self._schluss_stand_statistik(verbrauch_sensor, ablesedatum)
            if (
                schluss_stand_statistik is not None
                and abs(schluss["ablesung"]["zaehlerstand"] - schluss_stand_statistik)
                > max(1.0, 0.05 * abs(schluss_stand_statistik))
            ):
                schluss_hinweise.append("abweichung")
            if schluss["verbrauch"] is None:
                schluss_hinweise.append("unbekannt")
            elif schluss["methode"] == "seit_ablesung":
                schluss_hinweise.append("zaehlerwechsel")
        if schluss is not None and schluss["verbrauch"] is not None and beginn is not None:
            v_schluss = schluss["verbrauch"]
            ablesedatum = schluss["ablesung"]["datum"]
            monate_schluss = laufzeit_monate if ende is not None else max(0, (ablesedatum - beginn).days) / _MONAT_TAGE
            ap_schluss: float | None = None
            if preis_segmente and sparte in PREISAENDERUNG_SPARTEN:
                segs = [s for s in preis_segmente if s["von"] <= ablesedatum]
                if verbrauch_bisher is not None:
                    # Verbrauch an den Stichtagen wie bei den Kosten bisher; der letzte Wert ist der gemeldete
                    grenzen_s = await self._verbrauch_grenzen(
                        segs, beginn, heute, verbrauch_bisher, verbrauch_sensor
                    )
                    grenzen_s = [min(g, v_schluss) for g in grenzen_s[: len(segs)]] + [v_schluss]
                    if len(grenzen_s) == len(segs) + 1:
                        ap_schluss = _arbeitspreis_kosten(segs, grenzen_s, gas_faktor)
                grund_schluss = _integral_monate(preis_segmente, "grundpreis", beginn, 0, monate_schluss) or 0.0
            else:
                if sparte == SPARTE_ELECTRICITY_HT_NT and schluss["verbrauch_ht"] is not None:
                    if arbeitspreis_ht is not None and (schluss["verbrauch_nt"] is None or arbeitspreis_nt is not None):
                        ap_schluss = schluss["verbrauch_ht"] * arbeitspreis_ht + (schluss["verbrauch_nt"] or 0.0) * (
                            arbeitspreis_nt or 0.0
                        )
                else:
                    _ap_s = (
                        arbeitspreis_gesamt_wasser
                        if sparte == WASSER_SPARTE and arbeitspreis_gesamt_wasser is not None
                        else arbeitspreis
                    )
                    if _ap_s is not None:
                        ap_schluss = v_schluss * gas_faktor * _ap_s
                grund_schluss = ((grundpreis or 0) + niederschlag_monat) * monate_schluss
            if ap_schluss is not None:
                schluss_kosten = round(ap_schluss + grund_schluss, 2)
                schluss_grundkosten = round(grund_schluss, 2)
            if abschlag is not None:
                if rest_zahlungen_bonus is not None or (preis_segmente and sparte in PREISAENDERUNG_SPARTEN):
                    # gebuchte Monatsraten bzw. Abschlaege je Abschnitt: oben schon ueber die Laufzeit summiert
                    schluss_abschlaege = abschlagssumme
                else:
                    schluss_abschlaege = round(_abschlag_bisher_gezahlt(abschlag, monate_schluss, beginn, data), 2)
            if schluss_kosten is not None:
                geschaetzt_gesamt = schluss_kosten
                prognose_real = (
                    round(schluss_abschlaege - schluss_kosten, 2) if schluss_abschlaege is not None else None
                )

        # ---- Neukundenbonus: wird mit der Jahresrechnung verrechnet ----
        # Er verbessert das Ergebnis zum Vertragsende (Prognose) und senkt den Abschlag, der fuer
        # die Restlaufzeit noetig ist. Den Saldo heute aendert er nicht: gutgeschrieben wird er
        # erst mit der Rechnung. Der Sofortbonus (schon ausgezahlt) zaehlt nur in den Gesamtkosten.
        neukundenbonus = _f(data.get(CONF_BONUS)) or 0.0
        sofortbonus = _f(data.get(CONF_SOFORTBONUS)) or 0.0
        if neukundenbonus and beginn is not None:
            if prognose_real is not None:
                prognose_real = round(prognose_real + neukundenbonus, 2)
            rest_monate_bonus = (
                rest_zahlungen_bonus
                if rest_zahlungen_bonus is not None
                else laufzeit_monate - max(0, (heute - beginn).days) / _MONAT_TAGE
            )
            if abschlag_anpassung_empfohlen is not None and rest_monate_bonus > 0:
                abschlag_anpassung_empfohlen = round(
                    abschlag_anpassung_empfohlen - neukundenbonus / rest_monate_bonus, 2
                )

        # ---- Kurz vor dem Vertragsende: kein Monatsbetrag fuer den Rest, sondern der Abschlag der naechsten Laufzeit ----
        # Unter ABSCHLAG_SPAET_MONATE Restmonaten (bzw. ausstehenden Zahlungen) fiele die ganze Nachzahlung auf einen
        # Monat. Der Sensorwert bleibt unveraendert (Automationen), Panel und Warnung sagen dann, was zu erwarten ist.
        abschlag_kurz_vor_ende = False
        abschlag_naechste_laufzeit: float | None = None
        if abschlag_anpassung_empfohlen is not None and beginn is not None and laufzeit_monate:
            rest_spaet = (
                rest_zahlungen_bonus
                if rest_zahlungen_bonus is not None
                else laufzeit_monate - max(0, (heute - beginn).days) / _MONAT_TAGE
            )
            abschlag_kurz_vor_ende = rest_spaet < ABSCHLAG_SPAET_MONATE
            abschlag_naechste_laufzeit = _abschlag_naechste_laufzeit(geschaetzt_gesamt, laufzeit_monate)
        # Vertrag ohne Ende, das erste Jahr ist vorbei: keine Restlaufzeit mehr, auf die sich der Abschlag verteilen
        # liesse, der Vertrag laeuft aber weiter. Empfohlen wird dann der Abschlag, der zu den Kosten eines Jahres
        # passt (rollierendes Jahr; uebernommen aus weskona/tariffy 1.33.4, #141 dort)
        if (
            abschlag_anpassung_empfohlen is None
            and _f(data.get(CONF_ABSCHLAG)) is not None
            and ende is None
            and beginn is not None
            and laufzeit_monate
            and (heute - beginn).days / _MONAT_TAGE >= laufzeit_monate
        ):
            abschlag_naechste_laufzeit = _abschlag_naechste_laufzeit(geschaetzt_gesamt, laufzeit_monate)
            abschlag_anpassung_empfohlen = abschlag_naechste_laufzeit

        # Tag/Nacht-Tarif (Economy 7 / TOU)
        arbeitspreis_nacht = _f(data.get(CONF_ARBEITSPREIS_NACHT))
        verbrauch_tag = _f(data.get(CONF_JAHRESVERBRAUCH_TAG))
        verbrauch_nacht = _f(data.get(CONF_JAHRESVERBRAUCH_NACHT))
        hat_tag_nacht = (
            arbeitspreis_nacht is not None
            and arbeitspreis is not None
            and verbrauch_tag is not None
            and verbrauch_nacht is not None
        )
        if hat_tag_nacht:
            tou_jahreskosten: float | None = round(
                verbrauch_tag * arbeitspreis + verbrauch_nacht * arbeitspreis_nacht, 2
            )
            # Effektiver Durchschnittspreis
            gesamt_verbrauch = (verbrauch_tag or 0) + (verbrauch_nacht or 0)
            if gesamt_verbrauch > 0:
                verbrauch_kwh = gesamt_verbrauch
        else:
            tou_jahreskosten = None

        # Tiered / Staffelpreise
        ist_tiered = bool(data.get(CONF_TIERED))
        tier_limits, tier_prices = _extract_tiers(data)
        tiered_jahreskosten: float | None = None
        effektiver_arbeitspreis: float | None = None  # Durchschnittspreis für Anzeige

        if ist_tiered and tier_prices and verbrauch_kwh:
            tiered_jahreskosten = _tiered_cost(verbrauch_kwh, tier_limits, tier_prices)
            if tiered_jahreskosten is not None and verbrauch_kwh > 0:
                effektiver_arbeitspreis = round(tiered_jahreskosten / verbrauch_kwh, 6)

        # Einspeiseverguetung — nur als Eingabewert gespeichert, keine Berechnung
        einspeiseverguetung = _f(data.get(CONF_EINSPEISEVERGUETUNG))

        # Verbrauch letzte Laufzeit (eingefroren beim Tarifwechsel)
        verbrauch_letzte_laufzeit = _f(data.get(CONF_VERBRAUCH_LETZTE_LAUFZEIT))
        verbrauch_letzte_laufzeit_monate = _f(data.get(CONF_VERBRAUCH_LETZTE_LAUFZEIT_MONATE))
        # Hat der Nutzer fuer die letzte Laufzeit in der Historie einen eigenen Verbrauch eingetragen, gilt dieser
        # Wert samt der echten Dauer dieser Laufzeit (verlaesslicher als der beim Wechsel eingefrorene)
        _eigen = _verbrauch_letzte_laufzeit_aus_historie(data.get(CONF_HISTORIE))
        if _eigen is not None:
            verbrauch_letzte_laufzeit, _eigen_monate = _eigen
            if _eigen_monate:
                verbrauch_letzte_laufzeit_monate = _eigen_monate

        # Empfohlener Abschlag auf Basis der letzten Vertragslaufzeit
        empfohlener_abschlag: float | None = None
        if verbrauch_letzte_laufzeit is not None and verbrauch_letzte_laufzeit > 0:
            _vll_kwh = verbrauch_letzte_laufzeit * gas_faktor  # Gas: zu kWh, sonst unveraendert
            _ap = (
                arbeitspreis_gesamt_wasser
                if sparte == WASSER_SPARTE and arbeitspreis_gesamt_wasser is not None
                else arbeitspreis
            )
            # Tatsächliche Dauer der letzten Laufzeit verwenden, nicht fest 12
            # Monate — nur als Fallback für vor diesem Fix eingefrorene Werte.
            _monate_alt = (
                verbrauch_letzte_laufzeit_monate
                if verbrauch_letzte_laufzeit_monate and verbrauch_letzte_laufzeit_monate > 0
                else 12.0
            )
            if _ap is not None:
                empfohlener_abschlag = round(
                    (_vll_kwh * _ap + ((grundpreis or 0) + niederschlag_monat) * _monate_alt) / _monate_alt, 2
                )

        monate = int(data.get(CONF_ERINNERUNG_MONATE) or 0)
        bestaetigt = bool(data.get(CONF_KUENDIGUNG_BESTAETIGT))
        frist = _monate_wert(data.get(CONF_KUENDIGUNGSFRIST))
        mindest = _monate_wert(data.get(CONF_MINDESTLAUFZEIT))
        # letzter Tag, an dem noch gekuendigt werden kann; die Erinnerung kommt `monate` davor
        kuendigung_bis = _minus_months(ende, frist) if (ende is not None and frist) else None
        erinnerung_datum = (
            _minus_months(ende, monate + frist) if (ende is not None and monate) else None
        )
        mindestlaufzeit_bis = _plus_months(beginn, mindest) if (beginn is not None and mindest) else None
        archiviert_am = _parse_date(data.get(CONF_ARCHIVIERT))
        archiviert = archiviert_am is not None
        aktiv = bool(
            erinnerung_datum is not None
            and ende is not None
            and erinnerung_datum <= heute <= ende
            and not bestaetigt
            and not archiviert
        )
        await self._handle_reminder(aktiv, ende, data)

        warnung_schwelle = float(
            data.get(CONF_ABSCHLAG_WARNUNG_SCHWELLE) or DEFAULT_ABSCHLAG_WARNUNG_SCHWELLE
        )
        warnung_aktiv = bool(
            data.get(CONF_ABSCHLAG_WARNUNG)
            and not verbrauch_geschaetzt  # eine Schaetzung loest keine Warnung aus
            and prognose_real is not None
            and prognose_real < -warnung_schwelle
            and not archiviert
        )
        await self._handle_abschlag_warnung(
            warnung_aktiv, prognose_real, abschlag_anpassung_empfohlen, data,
            kurz_vor_ende=abschlag_kurz_vor_ende, naechste_laufzeit=abschlag_naechste_laufzeit,
        )
        # warnung_aktiv bleibt bewusst unabhaengig von "bestaetigt" (siehe
        # _handle_abschlag_warnung), damit sich eine erneut verschlechterte
        # Prognose spaeter wieder frisch meldet. Fuer die Button-Sichtbarkeit
        # (soll nach Bestaetigen verschwinden) daher ein separates Flag.
        warnung_zu_bestaetigen = bool(
            warnung_aktiv and not data.get(CONF_ABSCHLAG_WARNUNG_BESTAETIGT)
        )

        # ---- Abfall: Leerungen der Behaelter eines Vertrags "Abfallgebuehren" ----
        # Die Jahresgebuehr bleibt die Pauschale des Vertrags; dazu kommen die Leerungen jeder Tonne mit dem Preis ihres
        # Tages. Kosten bisher, Kosten im Jahr und Kosten ueber die Laufzeit enthalten sie, damit alle Summen stimmen.
        # Mit einer Jahresgebuehr (laut Bescheid) ist der Betrag des Vertrags die Zahlung (Jahresgebuehr plus
        # Vorauszahlung auf die Leerungen); Kosten sind Jahresgebuehr und Leerungen. Dann gibt es wie bei Strom und Gas
        # einen Saldo (was von der Vorauszahlung uebrig ist) und eine Prognose zum Laufzeitende (Nach-/Rueckzahlung).
        abfall_daten: dict[str, Any] | None = None
        abfall_saldo = False
        if abfall_mod.moeglich(data):
            termine = self.leerungen.termine() if self.leerungen is not None else []
            jahresgebuehr = abfall_mod.jahresgebuehr(data)
            if data.get(CONF_BEHAELTER):
                abfall_daten = abfall_mod.kosten(data, termine, beginn, ende, heute)
            if jahresgebuehr is not None and beginn is not None and sparte not in METERED_SPARTEN:
                leer = abfall_daten or {"kosten_bisher": 0.0, "kosten_rest": 0.0, "kosten_jahr": 0.0}
                # die Jahresgebuehr ist mit dem Bescheid faellig: sie zaehlt ab Beginn ganz, je Jahr der Laufzeit (eine
                # Laufzeit vom 1.1. bis 31.12. ist genau ein Jahr, nicht 364/365 davon)
                jahre = (((ende - beginn).days + 1) if ende is not None else 365) / 365.25
                if abs(jahre - round(jahre)) < 0.02:
                    jahre = float(round(jahre))
                gebuehr_laufzeit = jahresgebuehr * max(jahre, 0.0)
                kosten_bisher = round(gebuehr_laufzeit + leer["kosten_bisher"], 2)
                if abschlag_bisher_gezahlt_wert is not None:
                    guthaben_bisher = round(abschlag_bisher_gezahlt_wert - kosten_bisher, 2)
                if abschlag is not None and not preis_segmente:
                    # die Zahlungen der Laufzeit in denselben ganzen Jahren (sonst fehlte einer Jahreszahlung ein Tag)
                    abschlagssumme = round(abschlag * 12 * max(jahre, 0.0), 2)
                if abschlagssumme is not None:
                    prognose_real = round(
                        abschlagssumme - (gebuehr_laufzeit + leer["kosten_bisher"] + leer["kosten_rest"]), 2
                    )
                kosten_jahr = round(jahresgebuehr + leer["kosten_jahr"], 2)
                abfall_saldo = True
            elif abfall_daten is not None:
                if sparte not in METERED_SPARTEN:
                    kosten_bisher = round((abschlag_bisher_gezahlt_wert or 0.0) + abfall_daten["kosten_bisher"], 2)
                    if abschlagssumme is not None:
                        abschlagssumme = round(abschlagssumme + abfall_daten["kosten_bisher"] + abfall_daten["kosten_rest"], 2)
                    if kosten_jahr is not None:
                        kosten_jahr = round(kosten_jahr + abfall_daten["kosten_jahr"], 2)
            abfall_daten = self._abfall_anzeige(data, abfall_daten, termine, heute)

        return {
            "abfall": abfall_daten,
            "abfall_moeglich": abfall_mod.moeglich(data),
            "abfall_saldo": abfall_saldo,
            "currency": currency,
            "gas_einheit": gas_einheit,
            "wasser_einheit": wasser_einheit,
            CONF_ARBEITSPREIS_ABWASSER: arbeitspreis_abwasser,
            CONF_ABWASSER_TYP: abwasser_typ,
            "arbeitspreis_gesamt_wasser": arbeitspreis_gesamt_wasser,
            # mit Aussenzaehler ist arbeitspreis_gesamt_wasser der gewichtete Preis des Hauptzaehlers (Garten- und
            # Abwasserwasser zusammen); der volle Preis aus Frischwasser und Abwasser steht hier
            "wasserpreis_voll": round(wasserpreis_voll, 6) if wasserpreis_voll is not None else None,
            "abwasser_pauschal_monat": abwasser_pauschal_monat,
            "niederschlag_flaeche": _f(data.get(CONF_NIEDERSCHLAG_FLAECHE)),
            "niederschlag_gebuehr": _f(data.get(CONF_NIEDERSCHLAG_GEBUEHR)),
            "niederschlag_jahr": niederschlag_jahr,
            "zaehlerstand_eingabe": data.get(CONF_ZAEHLERSTAND_EINGABE) if sparte in METERED_SPARTEN else None,
            "aussenzaehler": aussen.get("liste") or [],
            "garten_verbrauch": aussen.get("garten_verbrauch"),
            "garten_kosten": aussen.get("garten_kosten"),
            "abwasserpflichtiger_verbrauch": aussen.get("abwasserpflichtig"),
            "abwasser_kosten": aussen.get("abwasser_kosten"),
            "hat_tag_nacht": hat_tag_nacht,
            CONF_EINSPEISEVERGUETUNG: einspeiseverguetung,
            CONF_ARBEITSPREIS_NACHT: arbeitspreis_nacht,
            CONF_JAHRESVERBRAUCH_TAG: verbrauch_tag,
            CONF_JAHRESVERBRAUCH_NACHT: verbrauch_nacht,
            "tou_jahreskosten": tou_jahreskosten,
            "ist_tiered": ist_tiered,
            "tier_limits": tier_limits,
            "tier_prices": tier_prices,
            "tiered_jahreskosten": tiered_jahreskosten,
            "effektiver_arbeitspreis": effektiver_arbeitspreis,
            CONF_SPARTE: sparte,
            CONF_ANBIETER: data.get(CONF_ANBIETER),
            CONF_KUNDENNUMMER: data.get(CONF_KUNDENNUMMER),
            CONF_TARIF: data.get(CONF_TARIF),
            CONF_ARBEITSPREIS: arbeitspreis,
            CONF_ARBEITSPREIS_SENSOR: arbeitspreis_sensor,
            CONF_ARBEITSPREIS_AUFSCHLAG: arbeitspreis_aufschlag,
            "arbeitspreis_aktuell": arbeitspreis_aktuell,
            CONF_GRUNDPREIS: grundpreis,
            CONF_ABSCHLAG: abschlag,
            CONF_JAHRESVERBRAUCH: verbrauch,
            CONF_BRENNWERT: brennwert,
            CONF_ZUSTANDSZAHL: zustandszahl,
            "verbrauch_kwh": verbrauch_kwh,
            CONF_ZAEHLERNUMMER: data.get(CONF_ZAEHLERNUMMER),
            CONF_VERSICHERUNGSART: data.get(CONF_VERSICHERUNGSART),
            CONF_HAUSKOSTENART: data.get(CONF_HAUSKOSTENART),
            CONF_ICON: data.get(CONF_ICON) or None,
            CONF_KENNZEICHEN: data.get(CONF_KENNZEICHEN),
            CONF_KM_START: _f(data.get(CONF_KM_START)),
            CONF_KM_PRO_JAHR: _f(data.get(CONF_KM_PRO_JAHR)),
            CONF_SF_HAFTPFLICHT: data.get(CONF_SF_HAFTPFLICHT) or None,
            CONF_KASKO: data.get(CONF_KASKO) or None,
            CONF_SF_KASKO: data.get(CONF_SF_KASKO) or None,
            CONF_SB_TEILKASKO: _f(data.get(CONF_SB_TEILKASKO)),
            CONF_SB_VOLLKASKO: _f(data.get(CONF_SB_VOLLKASKO)),
            CONF_MARKTLOKATION: data.get(CONF_MARKTLOKATION),
            CONF_PREISGARANTIE: _parse_date(data.get(CONF_PREISGARANTIE)),
            CONF_BONUS: _f(data.get(CONF_BONUS)),
            CONF_SOFORTBONUS: _f(data.get(CONF_SOFORTBONUS)),
            # eine beim Bearbeiten gemerkte Abschlagsaenderung (vorheriger Wert bis zum Datum)
            "abschlag_aenderung": (
                {
                    "datum": data.get(CONF_ABSCHLAG_AB_DATUM),
                    "vorher": _f(data.get(CONF_ABSCHLAG_VORHERIGER_WERT)),
                }
                if data.get(CONF_ABSCHLAG_AB_DATUM) and _f(data.get(CONF_ABSCHLAG_VORHERIGER_WERT))
                else None
            ),
            CONF_OEKOSTROM: bool(data.get(CONF_OEKOSTROM)),
            CONF_BEGINN: beginn,
            CONF_ENDE: ende,
            "restlaufzeit": restlaufzeit,
            "jahreskosten": abschlagssumme,
            "zahlweise": zahlweise,
            "abschlag_jahr": abschlag_jahr,
            "abschlag_je_zahlung": abschlag_je_zahlung,
            "kosten_jahr": kosten_jahr,
            "erste_zahlung": _parse_date(data.get(CONF_ERSTE_ZAHLUNG)),
            "naechste_zahlung": naechste_zahlung,
            "abschlag_bisher_gezahlt": abschlag_bisher_gezahlt_wert,
            "preisaenderungen": _preisaenderungen_anzeige(data, beginn, heute),
            "naechste_preisaenderung": naechste_preisaenderung,
            # ohne gespeicherte Einstellung (Vertraege vor 1.34.0): Durchschnitt wie bisher
            "prognose": data.get(CONF_PROGNOSE) or (PROGNOSE_DURCHSCHNITT if sparte in ENERGIE_SPARTEN else None),
            "prognose_methode": prognose_methode,
            "preisaenderung_moeglich": bool(
                (sparte in PREISAENDERUNG_SPARTEN or sparte in PREISAENDERUNG_PAUSCHAL_SPARTEN)
                and not arbeitspreis_sensor
                and beginn is not None
                and not archiviert
            ),
            "preis_basis": (
                {
                    "arbeitspreis": _f(data.get(CONF_ARBEITSPREIS)),
                    "grundpreis": _f(data.get(CONF_GRUNDPREIS)),
                    "abschlag": _f(data.get(CONF_ABSCHLAG)),
                }
                if data.get(CONF_PREISAENDERUNGEN)
                else None
            ),
            "verbrauch_bisher": verbrauch_bisher,
            # Verbrauch bisher (und alles daraus) geschaetzt aus dem Jahresverbrauch, ohne Zaehler
            "verbrauch_geschaetzt": verbrauch_geschaetzt,
            "statistik_brueche": self._statistik_brueche_melden(),
            "verbrauch_hochgerechnet": verbrauch_hochgerechnet,
            "prognose_monate": prognose_monate,
            "prognose_real": prognose_real,
            "abschlag_anpassung_empfohlen": abschlag_anpassung_empfohlen,
            "abschlag_kurz_vor_ende": abschlag_kurz_vor_ende,
            "abschlag_naechste_laufzeit": abschlag_naechste_laufzeit,
            # offener Vertrag ueber ein Jahr: "hochgerechnet" ist der Verbrauch der letzten 365 Tage
            "verbrauch_rollierend": verbrauch_rollierend,
            "kosten_bisher": kosten_bisher,
            # Statistik im Panel: Kosten bis Vertragsende (Hochrechnung, ohne Bonus) und der Grundpreis-Anteil daran
            "kosten_prognose_gesamt": round(geschaetzt_gesamt, 2) if geschaetzt_gesamt is not None else None,
            "grundkosten_bisher": grundkosten_bisher,
            "grundkosten_gesamt": grundkosten_gesamt,
            "guthaben_bisher": (
                round(guthaben_bisher + einmal_laufend, 2) if guthaben_bisher is not None else None
            ),
            "einmalposten": einmal_liste,
            "einmal_summe": einmal_gesamt,
            "verbrauch_letzte_laufzeit": verbrauch_letzte_laufzeit,
            "verbrauch_letzte_laufzeit_monate": verbrauch_letzte_laufzeit_monate,
            # Schlussablesung (der an den Anbieter gemeldete Stand) und die Schlussrechnung, die daraus folgt
            "schlussablesung": schluss_mod.anzeige(schluss["ablesung"] if schluss else None),
            "schlussablesung_moeglich": schluss_mod.moeglich(data),
            "schluss_verbrauch": schluss["verbrauch"] if schluss else None,
            "schluss_verbrauch_ht": schluss["verbrauch_ht"] if schluss else None,
            "schluss_verbrauch_nt": schluss["verbrauch_nt"] if schluss else None,
            "schluss_methode": schluss["methode"] if schluss else None,
            "schluss_kosten": schluss_kosten,
            "schluss_grundkosten": schluss_grundkosten,
            "schluss_abschlaege": schluss_abschlaege,
            # wie der Saldo der Jahresrechnung: mit dem Neukundenbonus
            "schluss_saldo": (
                round(schluss_abschlaege - schluss_kosten + neukundenbonus, 2)
                if schluss_kosten is not None and schluss_abschlaege is not None
                else None
            ),
            "schluss_hinweise": schluss_hinweise,
            "schluss_stand_statistik": (
                round(schluss_stand_statistik, 3) if schluss_stand_statistik is not None else None
            ),
            # Anfangsstand der Laufzeit (eingetragen oder aus der Schlussablesung des Vorgaengers uebernommen)
            "startwert": _f(data.get(CONF_VERBRAUCH_START_WERT)),
            "startwert_nt": _f(data.get(CONF_VERBRAUCH_START_WERT_NT)),
            "startwert_quelle": schluss_mod.startwert_quelle(data),
            "startwert_zu_hoch": self._startwert_zu_hoch,
            "empfohlener_abschlag": empfohlener_abschlag,
            "erinnerung_datum": erinnerung_datum,
            "erinnerung_aktiv": aktiv,
            "erinnerung_bestaetigt": bestaetigt,
            "erinnerung_monate": monate,
            "kuendigungsfrist": frist or None,
            "kuendigung_bis": kuendigung_bis,
            "mindestlaufzeit": mindest or None,
            "mindestlaufzeit_bis": mindestlaufzeit_bis,
            "abschlag_warnung_aktiv": warnung_aktiv,
            "abschlag_warnung_zu_bestaetigen": warnung_zu_bestaetigen,
            "wechsel": _parse_date(nxt.get(NEXT_PREFIX + CONF_BEGINN)) if nxt else None,
            "next": nxt,
            "archiviert": archiviert,
            "archiviert_am": archiviert_am,
            # abgelaufen, kein Folgevertrag geplant, noch nicht archiviert
            "archivierbar": bool(
                ende is not None and ende < heute and not nxt and not archiviert
            ),
            "historie": list(data.get(CONF_HISTORIE) or []),
            **self._gesamtkosten(
                data,
                beginn,
                kredit.get("kredit_gezahlt") if ist_kredit else kosten_bisher,
                abschlag_bisher_gezahlt_wert,
                archiviert,
                # der Sofortbonus der laufenden Laufzeit (bei einer archivierten steht er schon
                # in ihrem Historien-Eintrag)
                einmal_gesamt + (0.0 if archiviert else sofortbonus),
            ),
            **{key: value for key, value in kredit.items() if key != "ende"},
            **(
                {
                    "naechste_zahlung": kredit.get("kredit_naechste_zahlung"),
                    "erste_zahlung": kredit.get("kredit_erste_zahlung"),
                    "laufzeit_monate": _f(data.get(CONF_LAUFZEIT_MONATE)),
                }
                if ist_kredit
                else {}
            ),
            # Pauschalvertrag mit Ende, nicht archiviert: laesst sich verlaengern (neuer Betrag, neues Ende)
            "verlaengerbar": bool(
                sparte not in METERED_SPARTEN and ende is not None and not archiviert
            ),
            CONF_ARBEITSPREIS_NT: arbeitspreis_nt,
            "arbeitspreis_ht": arbeitspreis_ht,
            CONF_ZAEHLERNUMMER_NT: data.get(CONF_ZAEHLERNUMMER_NT),
            "verbrauch_bisher_ht": verbrauch_bisher_ht,
            "verbrauch_bisher_nt": verbrauch_bisher_nt,
            "kosten_ht_bisher": kosten_ht_bisher,
            "kosten_nt_bisher": kosten_nt_bisher,
        }
