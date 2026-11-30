"""Abfall: Behaelter, Abholtermine (ICS), Nachfrage an mehrere Geraete, Zaehler und Kosten der Leerungen."""

from __future__ import annotations

from datetime import date

import pytest
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component

from custom_components.tariffy import abfall, abfallkalender, backup, leerungen
from custom_components.tariffy.const import CONF_BEHAELTER

from .test_objekte import _add, _call, _statistics  # noqa: F401  (fixture)
from .test_panel import frontend_env  # noqa: F401  (fixture)

# so sieht die Datei der AVL Ludwigsburg aus (Titel mit "ue" und Leerzeichen am Ende, Ganztagestermine)
AVL = """BEGIN:VCALENDAR\r
PRODID:https://kundenportal.avl-lb.de/WasteManagementLudwigsburg\r
VERSION:2.0\r
X-WR-CALNAME:Abfuhrtermine\r
BEGIN:VEVENT\r
DTSTART;VALUE=DATE:20261201\r
DTEND;VALUE=DATE:20261202\r
LOCATION;LANGUAGE=de:Musterstrasse 1\\, 71282 Hemmingen\r
DESCRIPTION;LANGUAGE=de:Leerungserinnerung\r
SUMMARY;LANGUAGE=de:Biomuellbehaelter \r
STATUS:CONFIRMED\r
END:VEVENT\r
BEGIN:VEVENT\r
DTSTART;VALUE=DATE:20261201\r
SUMMARY;LANGUAGE=de:Gelbe Tonne \r
END:VEVENT\r
BEGIN:VEVENT\r
DTSTART;VALUE=DATE:20261208\r
SUMMARY;LANGUAGE=de:Restmuellbehae\r
 lter \r
END:VEVENT\r
BEGIN:VEVENT\r
DTSTART;VALUE=DATE:20261215\r
SUMMARY;LANGUAGE=de:Biomuellbehaelter \r
END:VEVENT\r
BEGIN:VEVENT\r
DTSTART;VALUE=DATE:20261222\r
SUMMARY;LANGUAGE=de:Restmuellbehaelter \r
END:VEVENT\r
BEGIN:VEVENT\r
DTSTART;VALUE=DATE:20261223\r
SUMMARY;LANGUAGE=de:Papierbehaelter \r
STATUS:CANCELLED\r
END:VEVENT\r
END:VCALENDAR\r
"""

ORIGINAL_URL_HOLEN = abfallkalender._url_holen  # noqa: SLF001 - der Fixture unten ersetzt ihn

ABFALL = {
    "sparte": "hauskosten", "hauskostenart": "waste", "anbieter": "Landratsamt Ludwigsburg",
    "abschlag": 86.61 / 12, "zahlweise": "yearly", "beginn": "2026-01-01", "ende": "2026-12-31",
    "erinnerung_monate": "0",
}
REST = {"name": "Restmüll 120 l", "art": "rest", "groesse": 120, "titel": ["Restmüll"],
        "preise": [{"ab": "2025-01-01", "betrag": 5.73}, {"ab": "2026-01-01", "betrag": 6.25}], "nachfragen": True}
BIO = {"name": "Bio 120 l", "art": "bio", "groesse": 120, "titel": ["Biomüll"],
       "preise": [{"ab": "2026-01-01", "betrag": "2,10"}], "sonder_preise": [{"ab": "2026-01-01", "betrag": 65.32}]}


class TestIcs:
    def test_reads_the_avl_file(self):
        termine = abfallkalender.ics_lesen(AVL, date(2026, 11, 29))
        assert termine == [
            (date(2026, 12, 1), "Biomuellbehaelter"),
            (date(2026, 12, 1), "Gelbe Tonne"),
            (date(2026, 12, 8), "Restmuellbehaelter"),  # gefaltete Zeile
            (date(2026, 12, 15), "Biomuellbehaelter"),
            (date(2026, 12, 22), "Restmuellbehaelter"),
        ]  # der abgesagte Papiertermin fehlt

    def test_titles_are_found_without_spaces(self):
        termine = abfallkalender.ics_lesen(AVL, date(2026, 11, 29))
        with pytest.MonkeyPatch.context() as mp:
            mp.setattr(abfallkalender.dt_util, "now", lambda: abfallkalender.dt_util.as_local(
                abfallkalender.datetime(2026, 11, 29, 12, tzinfo=abfallkalender.dt_util.UTC)))
            titel = abfallkalender.titel_gefunden(termine)
        assert [(t["titel"], t["anzahl"]) for t in titel] == [
            ("Biomuellbehaelter", 2), ("Gelbe Tonne", 1), ("Restmuellbehaelter", 2),
        ]

    def test_weekly_rule_and_exception(self):
        text = (
            "BEGIN:VCALENDAR\nBEGIN:VEVENT\nDTSTART;VALUE=DATE:20270105\nRRULE:FREQ=WEEKLY;INTERVAL=2;COUNT=4\n"
            "EXDATE;VALUE=DATE:20270119\nSUMMARY:Restmüll\nEND:VEVENT\nEND:VCALENDAR\n"
        )
        assert [t for t, _ in abfallkalender.ics_lesen(text, date(2027, 1, 1))] == [
            date(2027, 1, 5), date(2027, 2, 2), date(2027, 2, 16),
        ]

    def test_not_a_calendar(self):
        with pytest.raises(abfallkalender.KalenderFehler):
            abfallkalender.ics_lesen("<html>Fehler</html>")


class TestLogik:
    @pytest.mark.parametrize(
        ("titel", "begriffe", "ergebnis"),
        [
            ("Restmuellbehaelter ", ["Restmüll"], True),
            ("Biomuellbehaelter ", ["Restmüll"], False),
            ("Bioabfall", ["Biomüll", "bioabfall"], True),
            ("Restmüll", [], False),
        ],
    )
    def test_titles_match_umlauts_and_spaces(self, titel, begriffe, ergebnis):
        assert abfall.passt(titel, begriffe) is ergebnis

    def test_price_of_the_day(self):
        preise = {"2025-01-01": 5.73, "2026-01-01": 6.25}
        assert abfall.preis_am(preise, date(2025, 12, 31)) == 5.73
        assert abfall.preis_am(preise, date(2026, 1, 1)) == 6.25
        assert abfall.preis_am(preise, date(2024, 6, 1)) == 5.73  # vor dem ersten Stand gilt der erste
        assert abfall.preis_am({}, date(2026, 1, 1)) is None

    def test_webcal_becomes_https(self):
        assert abfall.url_pruefen("webcal://kundenportal.avl-lb.de/x?a=1") == "https://kundenportal.avl-lb.de/x?a=1"
        with pytest.raises(abfall.AbfallError):
            abfall.url_pruefen("kein link")

    def test_costs_and_quote(self):
        data = {
            "sparte": "hauskosten", "hauskostenart": "waste",
            CONF_BEHAELTER: [{
                "id": "r", "name": "Rest", "titel": ["Restmüll"], "preise": {"2026-01-01": 6.25},
                "leerungen": ["2026-01-13", "2026-02-10", "2025-12-30"],
            }],
        }
        # 4 vergangene Termine in der Laufzeit, 2 davon geleert: Quote 0,5; 2 Termine bis zum Ende
        termine = [(date(2026, 1, d), "Restmuellbehaelter ") for d in (13, 27)] + [
            (date(2026, 2, 10), "Restmuellbehaelter "), (date(2026, 2, 24), "Restmuellbehaelter "),
            (date(2026, 3, 10), "Restmuellbehaelter "), (date(2026, 3, 24), "Restmuellbehaelter "),
        ]
        k = abfall.kosten(data, termine, date(2026, 1, 1), date(2026, 3, 31), date(2026, 3, 1))
        b = k["behaelter"][0]
        assert b["leerungen_bisher"] == 2  # die Leerung vom Dezember gehoert zur vorigen Laufzeit
        assert b["kosten_bisher"] == 12.5
        assert b["quote"] == 0.5
        assert b["naechste_leerung"] == date(2026, 3, 10)
        assert k["kosten_rest"] == 6.25  # 2 Termine x 6,25 x 0,5
        assert b["prognose_laufzeit"] == 18.75

    def test_a_flat_structure_fits_into_a_backup(self):
        data = {"sparte": "hauskosten", CONF_BEHAELTER: [{
            "id": "r", "name": "Rest", "art": "rest", "titel": ["Restmüll"], "preise": {"2026-01-01": 6.25},
            "sonder_preise": {}, "leerungen": ["2026-01-13"] * 200, "sonder": [], "nachfragen": True,
        }], "_abfall": {"url": "https://x", "ziele": ["mobile_app_a"], "offen": {"2026-01-13": ["r"]}}}
        cleaned = backup.sanitize_contract({"title": "Abfall", "data": data})
        assert cleaned["data"][CONF_BEHAELTER][0]["preise"] == {"2026-01-01": 6.25}
        assert cleaned["data"]["_abfall"]["offen"] == {"2026-01-13": ["r"]}


# ------------------------------------------------------------------ in Home Assistant
@pytest.fixture(autouse=True)
def _kein_netz(monkeypatch):
    """Der Abruf beim Einrichten liest die Datei oben statt aus dem Netz."""
    async def holen(_hass, _url):
        return AVL

    monkeypatch.setattr(abfallkalender, "_url_holen", holen)


@pytest.fixture
def notify_calls(hass: HomeAssistant):
    """Zwei Handys (Companion-App) und ein anderer notify-Dienst."""
    calls: list[tuple[str, dict]] = []

    async def handler(call: ServiceCall) -> None:
        calls.append((call.service, dict(call.data)))

    for name in ("mobile_app_sascha", "mobile_app_micaela", "familie_telegram"):
        hass.services.async_register("notify", name, handler)
    return calls


async def _vertrag(hass: HomeAssistant, freezer, client, heute: str = "2026-11-30 12:00:00"):
    freezer.move_to(heute)
    hass.config.language = "de"
    assert await async_setup_component(hass, "counter", {})
    entry = await _add(hass, "Abfallgebühren", dict(ABFALL))
    for values in (REST, BIO):
        reply = await _call(client, "behaelter_save", entry_id=entry.entry_id, values=values)
        assert reply["success"], reply
        await hass.async_block_till_done()
    reply = await _call(client, "abfall_save", entry_id=entry.entry_id, values={
        "url": "webcal://kundenportal.avl-lb.de/WasteManagementLudwigsburg/x?StandortID=1",
        "uhrzeit": "18:00", "vortag": True, "ziele": ["mobile_app_sascha", "notify.mobile_app_micaela", "familie_telegram"],
    })
    assert reply["success"], reply
    speicher = await abfallkalender.async_speicher(hass)
    await speicher.async_merken(
        entry.entry_id, "https://kundenportal.avl-lb.de/WasteManagementLudwigsburg/x?StandortID=1",
        abfallkalender.ics_lesen(AVL, date(2026, 11, 30)),
    )
    await hass.async_block_till_done()
    entry = hass.config_entries.async_get_entry(entry.entry_id)
    return entry


def _ids(entry):
    return {b["name"]: b["id"] for b in abfall.behaelter_liste(entry.data)}


class TestImPanel:
    async def test_settings_are_stored_and_kept_from_the_panel_payload(
        self, frontend_env, hass, hass_ws_client, freezer, notify_calls  # noqa: F811
    ):
        client = await hass_ws_client()
        entry = await _vertrag(hass, freezer, client)
        cfg = abfall.einstellungen(entry.data)
        assert cfg["url"].startswith("https://kundenportal.avl-lb.de/")
        assert cfg["ziele"] == ["mobile_app_sascha", "mobile_app_micaela", "familie_telegram"]
        reply = await _call(client, "abfall_einstellungen", entry_id=entry.entry_id)
        assert reply["result"]["dienste"][:2] == ["mobile_app_micaela", "mobile_app_sascha"]  # die Handys zuerst
        # das Panel (jeder Benutzer) bekommt weder die Adresse noch die Ziele
        reply = await _call(client, "contracts")
        payload = next(c for c in reply["result"]["contracts"] if c["entry_id"] == entry.entry_id)
        assert "url" not in payload["abfall"] and "ziele" not in payload["abfall"]
        assert payload["abfall"]["quelle"] == "url" and payload["abfall"]["ziele_anzahl"] == 3
        assert {t["titel"] for t in payload["abfall"]["titel_gefunden"]} >= {"Restmuellbehaelter", "Biomuellbehaelter"}
        rest = next(b for b in payload["abfall"]["behaelter"] if b["art"] == "rest")
        assert rest["naechste_leerung"] == "2026-12-08"
        # der Kalender und der Sensor "Naechste Leerung"
        kalender = [e for e in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id) if e.domain == "calendar"]
        assert len(kalender) == 1
        sensor = er.async_get(hass).async_get_entity_id("sensor", "tariffy", f"{entry.entry_id}_leerung_{rest['id']}")
        assert hass.states.get(sensor).state == "2026-12-08"

    @pytest.mark.parametrize(
        ("values", "code"),
        [
            ({"name": ""}, "invalid_name"),
            ({"name": "X", "art": "atom"}, "invalid_art"),
            ({"name": "X", "preise": [{"ab": "2026-13-01", "betrag": 1}]}, "invalid_preis"),
            ({"name": "X", "preise": [{"ab": "2026-01-01", "betrag": -1}]}, "invalid_preis"),
        ],
    )
    async def test_invalid_bins(self, frontend_env, hass, hass_ws_client, values, code):  # noqa: F811
        client = await hass_ws_client()
        entry = await _add(hass, "Abfall", dict(ABFALL))
        reply = await _call(client, "behaelter_save", entry_id=entry.entry_id, values=values)
        assert reply["error"]["code"] == code

    async def test_not_for_other_contracts(self, frontend_env, hass, hass_ws_client):  # noqa: F811
        client = await hass_ws_client()
        entry = await _add(hass, "Internet", {**ABFALL, "sparte": "internet"})
        reply = await _call(client, "behaelter_save", entry_id=entry.entry_id, values=REST)
        assert reply["error"]["code"] == "not_available"

    async def test_counter_helper_and_template_sensor(self, frontend_env, hass, hass_ws_client, freezer, notify_calls):  # noqa: F811
        client = await hass_ws_client()
        entry = await _vertrag(hass, freezer, client)
        bid = _ids(entry)["Restmüll 120 l"]
        await client.send_json_auto_id({"type": "counter/create", "name": "Leerungen Restmüll 120 l", "initial": 0,
                                        "step": 1, "minimum": 0, "restore": True, "icon": "mdi:trash-can"})
        helfer = await client.receive_json()
        assert helfer["success"], helfer
        reply = await _call(client, "behaelter_zaehler", entry_id=entry.entry_id, behaelter=bid,
                            zaehler=helfer["result"]["id"], name="Leerungen Restmüll 120 l")
        assert reply["success"], reply
        await hass.async_block_till_done()
        sensor = reply["result"]["sensor"]
        state = hass.states.get(sensor)
        assert state.attributes["state_class"] == "total_increasing"
        assert er.async_get(hass).async_get(sensor).platform == "template"
        # eine Leerung erhoeht den Zaehler, der Sensor folgt; eine geloeschte senkt ihn wieder
        reply = await _call(client, "leerung_save", entry_id=entry.entry_id, behaelter=bid, datum="2026-11-24")
        assert reply["result"] == {"neu": True}
        await hass.async_block_till_done()
        assert hass.states.get("counter.leerungen_restmull_120_l").state == "1"
        assert hass.states.get(sensor).state == "1"
        reply = await _call(client, "leerung_save", entry_id=entry.entry_id, behaelter=bid, datum="2026-11-24")
        assert reply["result"] == {"neu": False}  # dieselbe Leerung zaehlt nur einmal
        assert hass.states.get("counter.leerungen_restmull_120_l").state == "1"
        reply = await _call(client, "leerung_delete", entry_id=entry.entry_id, behaelter=bid, datum="2026-11-24")
        assert reply["success"]
        await hass.async_block_till_done()
        assert hass.states.get("counter.leerungen_restmull_120_l").state == "0"
        # der Dienst findet den Behaelter ueber seinen Zaehler
        result = await hass.services.async_call(
            "tariffy", "leerung_erfassen", {"entity_id": "counter.leerungen_restmull_120_l", "datum": "2026-11-10"},
            blocking=True, return_response=True,
        )
        assert result == {"neu": True, "datum": "2026-11-10"}
        assert hass.states.get("counter.leerungen_restmull_120_l").state == "1"


class TestNachfrage:
    async def test_asks_every_device_and_clears_it_everywhere(
        self, frontend_env, hass, hass_ws_client, freezer, notify_calls  # noqa: F811
    ):
        client = await hass_ws_client()
        entry = await _vertrag(hass, freezer, client)
        ids = _ids(entry)
        # am Vortag um 18:00 fragt Tariffy nach dem 1.12. (Bio; die Gelbe Tonne ist kein Behaelter)
        freezer.move_to("2026-11-30 17:00:00+00:00")  # 18:00 in Berlin
        planer = leerungen.planer_von(entry)
        await planer._frage_zeit(None)  # noqa: SLF001
        await hass.async_block_till_done()
        gesendet = {name: daten for name, daten in notify_calls}
        assert set(gesendet) == {"mobile_app_sascha", "mobile_app_micaela", "familie_telegram"}
        handy = gesendet["mobile_app_sascha"]
        assert "Bio 120 l" in handy["message"] and "morgen" in handy["message"]
        tag = handy["data"]["tag"]
        assert tag == gesendet["mobile_app_micaela"]["data"]["tag"]  # derselbe tag auf allen Geraeten
        aktionen = [a["action"] for a in handy["data"]["actions"]]
        assert aktionen == [f"TARIFFY_LEERUNG|{entry.entry_id}|2026-12-01|{ids['Bio 120 l']}",
                            f"TARIFFY_LEERUNG|{entry.entry_id}|2026-12-01|keine"]
        assert "data" not in gesendet["familie_telegram"]  # ohne Companion-App nur der Text
        assert abfall.offen(hass.config_entries.async_get_entry(entry.entry_id).data, date(2026, 11, 30)) == {
            "2026-12-01": [ids["Bio 120 l"]]
        }
        # ein zweites Mal am selben Tag (Neustart, Neuladen) fragt nicht noch einmal
        notify_calls.clear()
        await planer._frage_zeit(None)  # noqa: SLF001
        assert notify_calls == []

        # Micaela tippt auf ihrem Handy auf "Bio 120 l ✓"
        hass.bus.async_fire("mobile_app_notification_action", {"action": aktionen[0]})
        await hass.async_block_till_done()
        entry = hass.config_entries.async_get_entry(entry.entry_id)
        assert abfall.behaelter(entry.data, ids["Bio 120 l"])["leerungen"] == ["2026-12-01"]
        assert abfall.offen(entry.data, date(2026, 11, 30)) == {}
        weg = [(name, daten) for name, daten in notify_calls if daten.get("message") == "clear_notification"]
        assert {name for name, _ in weg} == {"mobile_app_sascha", "mobile_app_micaela"}
        assert all(daten["data"]["tag"] == tag for _, daten in weg)

    async def test_two_bins_and_the_answer_in_the_panel(
        self, frontend_env, hass, hass_ws_client, freezer, notify_calls  # noqa: F811
    ):
        client = await hass_ws_client()
        entry = await _vertrag(hass, freezer, client)
        ids = _ids(entry)
        # beide am selben Tag: Knoepfe "Beide", "Nur Restmüll", "Nur Bio"
        planer = leerungen.planer_von(entry)
        speicher = await abfallkalender.async_speicher(hass)
        await speicher.async_merken(entry.entry_id, abfall.einstellungen(entry.data)["url"], [
            (date(2026, 12, 8), "Restmuellbehaelter "), (date(2026, 12, 8), "Biomuellbehaelter "),
        ])
        await planer.async_fragen(date(2026, 12, 8))
        handy = next(d for n, d in notify_calls if n == "mobile_app_sascha")
        assert [a["title"] for a in handy["data"]["actions"]] == ["Beide ✓", "Nur Restmüll 120 l", "Nur Bio 120 l"]
        # im Panel: nur Restmuell rausgestellt
        reply = await _call(client, "leerung_antwort", entry_id=entry.entry_id, datum="2026-12-08",
                            behaelter=[ids["Restmüll 120 l"]])
        assert reply["result"] == {"eingetragen": [ids["Restmüll 120 l"]]}
        entry = hass.config_entries.async_get_entry(entry.entry_id)
        assert abfall.behaelter(entry.data, ids["Restmüll 120 l"])["leerungen"] == ["2026-12-08"]
        assert abfall.behaelter(entry.data, ids["Bio 120 l"])["leerungen"] == []
        assert abfall.offen(entry.data, date(2026, 12, 8)) == {}

    async def test_without_a_reachable_target_a_notification_in_home_assistant(
        self, frontend_env, hass, hass_ws_client, freezer  # noqa: F811
    ):
        client = await hass_ws_client()
        freezer.move_to("2026-11-30 12:00:00")
        entry = await _add(hass, "Abfall", dict(ABFALL))
        await _call(client, "behaelter_save", entry_id=entry.entry_id, values=BIO)
        await _call(client, "abfall_save", entry_id=entry.entry_id, values={"url": "https://x.example/a.ics"})
        await hass.async_block_till_done()
        speicher = await abfallkalender.async_speicher(hass)
        await speicher.async_merken(entry.entry_id, "https://x.example/a.ics", [(date(2026, 12, 1), "Biomuellbehaelter")])
        entry = hass.config_entries.async_get_entry(entry.entry_id)
        await leerungen.planer_von(entry).async_fragen(date(2026, 12, 1))
        await hass.async_block_till_done()
        assert f"tariffy_leerung_{entry.entry_id}" in hass.data["persistent_notification"]


class TestKosten:
    async def test_collections_count_in_the_costs(self, frontend_env, hass, hass_ws_client, freezer, notify_calls):  # noqa: F811
        client = await hass_ws_client()
        entry = await _vertrag(hass, freezer, client)
        ids = _ids(entry)
        for datum in ("2026-01-13", "2026-02-10", "2026-03-10"):
            await _call(client, "leerung_save", entry_id=entry.entry_id, behaelter=ids["Restmüll 120 l"], datum=datum)
        await _call(client, "leerung_save", entry_id=entry.entry_id, behaelter=ids["Bio 120 l"], datum="2026-06-02",
                    sonder=True)
        await hass.async_block_till_done()
        data = entry.runtime_data.data
        # Jahresgebuehr (jaehrlich, schon bezahlt) + 3 x 6,25 Restmuell + 65,32 Sonderleerung
        assert data["abschlag_bisher_gezahlt"] == 86.61
        assert data["kosten_bisher"] == round(86.61 + 18.75 + 65.32, 2)
        bio = next(b for b in data["abfall"]["behaelter"] if b["id"] == ids["Bio 120 l"])
        assert bio["sonder_bisher"] == 1
        # bis zum Vertragsende kommen die zwei Restmuell- und die zwei Biotermine im Dezember dazu (Quote 1)
        assert data["abfall"]["kosten_rest"] == round(2 * 6.25 + 2 * 2.10, 2)

    async def test_bins_go_along_to_the_next_term(self, frontend_env, hass, hass_ws_client, freezer, notify_calls):  # noqa: F811
        client = await hass_ws_client()
        entry = await _vertrag(hass, freezer, client)
        hass.config_entries.async_update_entry(entry, options={"next_beginn": "2027-01-01", "next_ende": "2027-12-31"})
        freezer.move_to("2027-01-01 12:00:00")
        await entry.runtime_data.async_refresh()
        await hass.async_block_till_done()
        entry = hass.config_entries.async_get_entry(entry.entry_id)
        assert [b["name"] for b in abfall.behaelter_liste(entry.data)] == ["Restmüll 120 l", "Bio 120 l"]
        assert abfall.einstellungen(entry.data)["url"].startswith("https://")


class TestAbruf:
    async def test_reads_the_whole_file_when_it_arrives_in_parts(self, hass: HomeAssistant, monkeypatch):
        """Ein Server schickt die Datei in mehreren Teilen: alle Termine zaehlen, nicht nur die des ersten Teils."""
        daten = AVL.encode()
        teile = [daten[:300], daten[300:900], daten[900:]]

        class Inhalt:
            async def iter_chunked(self, _n):
                for teil in teile:
                    yield teil

            async def read(self, _n=-1):  # so las beta.4: nur der erste Teil
                return teile[0]

        class Antwort:
            status = 200
            content = Inhalt()

            async def __aenter__(self):
                return self

            async def __aexit__(self, *_args):
                return False

        class Sitzung:
            def get(self, *_args, **_kwargs):
                return Antwort()

        monkeypatch.setattr(abfallkalender, "async_get_clientsession", lambda _hass: Sitzung())
        text = await ORIGINAL_URL_HOLEN(hass, "https://x")
        titel = {s for _t, s in abfallkalender.ics_lesen(text, date(2026, 11, 29))}
        assert titel == {"Biomuellbehaelter", "Gelbe Tonne", "Restmuellbehaelter"}


class TestSaldo:
    async def test_annual_fee_gives_balance_and_forecast(self, frontend_env, hass, hass_ws_client, freezer, notify_calls):  # noqa: F811
        """Bescheid 2026: Jahresgebuehr 132,91 EUR, Vorauszahlung Leerungen 160,75 EUR, zusammen 293,66 EUR."""
        client = await hass_ws_client()
        entry = await _vertrag(hass, freezer, client)
        hass.config_entries.async_update_entry(entry, data={**entry.data, "abschlag": 293.66 / 12})
        reply = await _call(client, "abfall_save", entry_id=entry.entry_id, values={
            "url": abfall.einstellungen(entry.data)["url"], "ziele": ["mobile_app_sascha"], "jahresgebuehr": "132,91",
        })
        assert reply["success"], reply
        await hass.async_block_till_done()
        entry = hass.config_entries.async_get_entry(entry.entry_id)
        ids = _ids(entry)
        for datum in ("2026-01-13", "2026-02-10", "2026-03-10"):
            await _call(client, "leerung_save", entry_id=entry.entry_id, behaelter=ids["Restmüll 120 l"], datum=datum)
        await _call(client, "leerung_save", entry_id=entry.entry_id, behaelter=ids["Bio 120 l"], datum="2026-06-02", sonder=True)
        await hass.async_block_till_done()
        data = entry.runtime_data.data
        assert data["abfall_saldo"] is True
        assert data["abschlag_bisher_gezahlt"] == 293.66
        assert data["kosten_bisher"] == round(132.91 + 3 * 6.25 + 65.32, 2)  # 216,98
        assert data["guthaben_bisher"] == round(293.66 - 216.98, 2)  # von der Vorauszahlung uebrig
        # bis zum 31.12. noch zweimal Restmuell und zweimal Bio
        assert data["prognose_real"] == round(293.66 - (216.98 + 2 * 6.25 + 2 * 2.10), 2)
        assert data["jahreskosten"] == 293.66  # die Zahlungen der Laufzeit, wie bei Strom und Gas
        assert data["kosten_jahr"] == round(132.91 + data["abfall"]["kosten_jahr"], 2)
        assert data["abfall"]["jahresgebuehr"] == 132.91
        # die Sensoren fuer Kosten bisher und Saldo gibt es jetzt auch fuer diesen Vertrag
        unique = {e.unique_id for e in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)}
        assert {f"{entry.entry_id}_guthaben_bisher", f"{entry.entry_id}_kosten_bisher"} <= unique
        # ohne Jahresgebuehr wieder wie vorher: Pauschale plus Leerungen, kein Saldo
        await _call(client, "abfall_save", entry_id=entry.entry_id, values={
            "url": abfall.einstellungen(entry.data)["url"], "jahresgebuehr": "",
        })
        await hass.async_block_till_done()
        data = hass.config_entries.async_get_entry(entry.entry_id).runtime_data.data
        assert data["abfall_saldo"] is False and data["guthaben_bisher"] is None and data["prognose_real"] is None

    async def test_an_older_panel_keeps_the_annual_fee(self, frontend_env, hass, hass_ws_client):  # noqa: F811
        client = await hass_ws_client()
        entry = await _add(hass, "Abfall", dict(ABFALL))
        await _call(client, "abfall_save", entry_id=entry.entry_id, values={"jahresgebuehr": 132.91})
        await _call(client, "abfall_save", entry_id=entry.entry_id, values={"uhrzeit": "19:00"})
        assert abfall.jahresgebuehr(hass.config_entries.async_get_entry(entry.entry_id).data) == 132.91


class TestBearbeiten:
    async def test_editing_the_contract_keeps_bins_and_calendar(self, frontend_env, hass, hass_ws_client, freezer, notify_calls):  # noqa: F811
        """Vertrag bearbeiten (zum Beispiel den Betrag laut Bescheid) liess in beta.4 bis beta.6 die Behaelter verschwinden."""
        from homeassistant.data_entry_flow import FlowResultType

        from .test_reconfigure import _form_defaults

        async def _reconfigure(hass, entry, first):
            result = await hass.config_entries.flow.async_init(
                "tariffy", context={"source": "reconfigure", "entry_id": entry.entry_id}
            )
            werte = {**_form_defaults(result), **first}
            while result["type"] is FlowResultType.FORM:  # jede Seite so abschicken, wie sie kommt
                result = await hass.config_entries.flow.async_configure(result["flow_id"], werte)
                werte = _form_defaults(result) if result["type"] is FlowResultType.FORM else {}
            assert result["reason"] == "reconfigure_successful", result
            await hass.async_block_till_done()
            return entry.data

        client = await hass_ws_client()
        entry = await _vertrag(hass, freezer, client)
        bid = _ids(entry)["Restmüll 120 l"]
        await _call(client, "leerung_save", entry_id=entry.entry_id, behaelter=bid, datum="2026-11-24")
        vorher_b = abfall.behaelter_liste(entry.data)
        vorher_a = abfall.einstellungen(entry.data)
        data = await _reconfigure(hass, entry, first={"tarif": "Bescheid 2026"})
        assert abfall.behaelter_liste(data) == vorher_b
        assert abfall.einstellungen(data) == vorher_a


def test_every_internal_key_survives_editing():
    """Was das Panel oder der Coordinator in den Vertragsdaten ablegt ("_..."), muss beim Bearbeiten bleiben."""
    from custom_components.tariffy import config_flow, const

    intern = {
        value for name, value in vars(const).items()
        if name.startswith("CONF_") and isinstance(value, str) and value.startswith("_")
    }
    # die Abschlagsaenderung pflegt das Bearbeiten selbst (_stamp_abschlag_change)
    erwartet = intern - {const.CONF_ABSCHLAG_AB_DATUM, const.CONF_ABSCHLAG_VORHERIGER_WERT}
    assert erwartet - set(config_flow._INTERNER_ZUSTAND) == set()  # noqa: SLF001


async def test_a_bin_can_use_an_existing_counter(frontend_env, hass, hass_ws_client, freezer, notify_calls):  # noqa: F811
    client = await hass_ws_client()
    entry = await _vertrag(hass, freezer, client)
    await client.send_json_auto_id({"type": "counter/create", "name": "Leerungen Bio", "initial": 0, "step": 1})
    assert (await client.receive_json())["success"]
    bid = _ids(entry)["Bio 120 l"]
    reply = await _call(client, "behaelter_save", entry_id=entry.entry_id, behaelter=bid,
                        values={**BIO, "zaehler": "counter.leerungen_bio"})
    assert reply["success"], reply
    await hass.async_block_till_done()
    entry = hass.config_entries.async_get_entry(entry.entry_id)
    assert abfall.behaelter(entry.data, bid)["zaehler"] == "counter.leerungen_bio"
    await _call(client, "leerung_save", entry_id=entry.entry_id, behaelter=bid, datum="2026-11-17")
    await hass.async_block_till_done()
    assert hass.states.get("counter.leerungen_bio").state == "1"
    reply = await _call(client, "behaelter_save", entry_id=entry.entry_id, behaelter=bid,
                        values={**BIO, "zaehler": "sensor.irgendwas"})
    assert reply["error"]["code"] == "invalid_zaehler"


async def test_several_collections_at_once(frontend_env, hass, hass_ws_client, freezer, notify_calls):  # noqa: F811
    client = await hass_ws_client()
    entry = await _vertrag(hass, freezer, client)
    await client.send_json_auto_id({"type": "counter/create", "name": "Leerungen Rest", "initial": 0, "step": 1})
    assert (await client.receive_json())["success"]
    bid = _ids(entry)["Restmüll 120 l"]
    await _call(client, "behaelter_save", entry_id=entry.entry_id, behaelter=bid, values={**REST, "zaehler": "counter.leerungen_rest"})
    await hass.async_block_till_done()
    await hass.services.async_call("counter", "set_value", {"entity_id": "counter.leerungen_rest", "value": 2}, blocking=True)
    # der Zaehler zaehlt die beiden schon mit: nicht erhoehen
    reply = await _call(client, "leerungen_nachtragen", entry_id=entry.entry_id, behaelter=bid,
                        daten=["2026-01-13", "2026-01-27"], zaehlen=False)
    assert reply["result"] == {"neu": 2}
    assert hass.states.get("counter.leerungen_rest").state == "2"
    # mit Erhoehen: nur die neuen zaehlen
    reply = await _call(client, "leerungen_nachtragen", entry_id=entry.entry_id, behaelter=bid,
                        daten=["2026-01-27", "2026-02-10", "2026-02-24"])
    assert reply["result"] == {"neu": 2}
    await hass.async_block_till_done()
    assert hass.states.get("counter.leerungen_rest").state == "4"
    entry = hass.config_entries.async_get_entry(entry.entry_id)
    assert abfall.behaelter(entry.data, bid)["leerungen"] == ["2026-01-13", "2026-01-27", "2026-02-10", "2026-02-24"]


async def test_the_test_question_does_not_use_up_the_real_one(frontend_env, hass, hass_ws_client, freezer, notify_calls):  # noqa: F811
    """1.44.0: "Nachfrage jetzt senden" merkte sich den Tag als gefragt, die Nachfrage um 19:30 blieb dann aus."""
    client = await hass_ws_client()
    entry = await _vertrag(hass, freezer, client)
    reply = await _call(client, "leerung_test", entry_id=entry.entry_id)
    assert reply["result"]["datum"] == "2026-12-01"
    tag = next(d["data"]["tag"] for n, d in notify_calls if n == "mobile_app_sascha")
    # im Test auf "Nicht rausgestellt" getippt
    hass.bus.async_fire("mobile_app_notification_action",
                        {"action": f"TARIFFY_LEERUNG|{entry.entry_id}|2026-12-01|keine"})
    await hass.async_block_till_done()
    notify_calls.clear()
    freezer.move_to("2026-11-30 17:00:00+00:00")
    await leerungen.planer_von(entry)._frage_zeit(None)  # noqa: SLF001
    await hass.async_block_till_done()
    assert {n for n, _d in notify_calls} == {"mobile_app_sascha", "mobile_app_micaela", "familie_telegram"}
    assert next(d["data"]["tag"] for n, d in notify_calls if n == "mobile_app_sascha") == tag


def test_a_collection_confirmed_the_evening_before_counts_at_once_and_only_once():
    """Am Vorabend bestaetigt: sofort in den Kosten (wie der Zaehler); am Abholtag nicht doppelt in der Prognose."""
    data = {
        "sparte": "hauskosten", "hauskostenart": "waste",
        CONF_BEHAELTER: [{"id": "b", "name": "Bio", "titel": ["Biomüll"], "preise": {"2026-01-01": 2.1},
                          "leerungen": ["2026-11-17", "2026-12-01"]}],
    }
    termine = [(date(2026, 12, d), "Biomuellbehaelter ") for d in (1, 15, 31)]
    for heute in (date(2026, 11, 30), date(2026, 12, 1)):
        k = abfall.kosten(data, termine, date(2026, 1, 1), date(2026, 12, 31), heute)
        assert k["kosten_bisher"] == 4.2, heute  # beide Leerungen
        assert k["kosten_rest"] == 4.2, heute  # nur noch 15.12. und 31.12.
        assert k["behaelter"][0]["prognose_laufzeit"] == 8.4, heute
