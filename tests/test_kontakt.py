"""Kontaktdaten eines Vertrags (Vertragsnummer, Portal-Link, Kuendigung, Telefon, Notiz); uebernommen aus
weskona/tariffy 1.34.0 und angepasst (das Panel bekommt sie hier ueber async_contracts nur fuer Administratoren).

Alles freiwillig: Vertraege ohne diese Felder aendern sich nicht.
"""

from __future__ import annotations

import pytest
from homeassistant.data_entry_flow import FlowResultType

from custom_components.tariffy import backup, panel
from custom_components.tariffy.diagnostics import TO_REDACT, async_get_config_entry_diagnostics
from custom_components.tariffy.kontakt import (
    KONTAKT_FELDER,
    MAX_LAENGE,
    email_ok,
    kontakt_bereinigen,
    kontakt_fehler,
    kontakt_pruefen_import,
    portal_url_ok,
)

from .test_coordinator import STROM
from .test_panel import frontend_env  # noqa: F401  (fixture)
from .test_reconfigure import _form_defaults

KONTAKT = {
    "vertragsnummer": "V-2025-77",
    "portal_url": "https://kundenportal.example.de/login",
    "kuendigung_email": "kuendigung@example.de",
    "kuendigung_post": "Stadtwerke Musterstadt\nKündigungen\n12345 Musterstadt",
    "telefon": "+49 123 4567",
    "notiz": "Zähler im Keller, Schlüssel beim Hausmeister",
}


class TestPruefung:
    @pytest.mark.parametrize(
        "url",
        ["https://example.com", "https://portal.example.de/login?x=1#a", "HTTPS://Example.com/a", "https://a.b:8443/x"],
    )
    def test_https_links_are_accepted(self, url):
        assert portal_url_ok(url)

    @pytest.mark.parametrize(
        "url",
        [
            "http://example.com",
            "javascript:alert(1)",
            "data:text/html,<script>1</script>",
            "ftp://example.com",
            "//example.com",
            "example.com",
            "https://",
            "https:///pfad",
            "https://exa mple.com",
            "https://example.com/" + "a" * 500,
            "",
        ],
    )
    def test_everything_else_is_refused(self, url):
        assert not portal_url_ok(url)

    @pytest.mark.parametrize("value", ["a@b.de", "kuendigung@stadtwerke.example.de", "a.b+c@d-e.org"])
    def test_valid_emails(self, value):
        assert email_ok(value)

    @pytest.mark.parametrize("value", ["a@b", "a b@c.de", "@b.de", "a@.de", "nur text", "a@b@c.de"])
    def test_invalid_emails(self, value):
        assert not email_ok(value)

    def test_errors_name_the_field(self):
        assert kontakt_fehler({"portal_url": "http://x.de"}) == {"portal_url": "portal_url_https"}
        assert kontakt_fehler({"kuendigung_email": "kaputt"}) == {"kuendigung_email": "email_ungueltig"}
        assert kontakt_fehler({"notiz": "x" * 1001}) == {"notiz": "kontakt_zu_lang"}
        assert kontakt_fehler({"telefon": "1" * 51}) == {"telefon": "kontakt_zu_lang"}

    def test_valid_and_empty_data_give_no_errors(self):
        assert kontakt_fehler(KONTAKT) == {}
        assert kontakt_fehler({"portal_url": "   ", "kuendigung_email": "", "notiz": None}) == {}
        assert kontakt_fehler({}) == {}

    def test_the_limits_are_met_exactly(self):
        for feld, grenze in MAX_LAENGE.items():
            if feld in ("portal_url", "kuendigung_email"):
                continue
            assert kontakt_fehler({feld: "x" * grenze}) == {}
            assert kontakt_fehler({feld: "x" * (grenze + 1)}) == {feld: "kontakt_zu_lang"}

    def test_cleaning_trims_and_drops_empty_fields_only(self):
        daten = {"anbieter": "X", "notiz": "  hallo  ", "telefon": "   ", "portal_url": "", "kundennummer": ""}
        assert kontakt_bereinigen(daten) == {"anbieter": "X", "notiz": "hallo", "kundennummer": ""}

    def test_import_drops_only_the_invalid_field(self):
        daten = {**KONTAKT, "portal_url": "javascript:alert(1)", "kuendigung_email": "kaputt", "anbieter": "X"}
        assert kontakt_pruefen_import(daten) == {
            "anbieter": "X",
            "vertragsnummer": KONTAKT["vertragsnummer"],
            "kuendigung_post": KONTAKT["kuendigung_post"],
            "telefon": KONTAKT["telefon"],
            "notiz": KONTAKT["notiz"],
        }


async def _create(hass, first, second=None):
    result = await hass.config_entries.flow.async_init("tariffy", context={"source": "user"})
    assert result["step_id"] == "user"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], first)
    return result


FIRST = {
    "name": "Internet Zuhause",
    "sparte": "internet",
    "anbieter": "Telekom",
    "beginn": "2026-01-01",
    "ende": "2026-12-31",
}


class TestFormular:
    async def test_the_form_offers_the_new_fields(self, hass):
        result = await hass.config_entries.flow.async_init("tariffy", context={"source": "user"})
        namen = {str(k) for k in result["data_schema"].schema}
        assert set(KONTAKT_FELDER) <= namen

    async def test_a_contract_is_created_with_its_contact_data(self, hass):
        result = await _create(hass, {**FIRST, **KONTAKT, "portal_url": "  https://portal.example.de  "})
        assert result["type"] is FlowResultType.FORM  # next step: the cost of a flat-rate contract
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"zahlweise": "monthly", "abschlag": 39.95}
        )
        assert result["type"] is FlowResultType.CREATE_ENTRY
        data = result["data"]
        for feld, wert in KONTAKT.items():
            assert data[feld] == (wert if feld != "portal_url" else "https://portal.example.de")

    async def test_empty_contact_fields_are_not_stored(self, hass):
        result = await _create(hass, {**FIRST, "telefon": "  ", "notiz": ""})
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"zahlweise": "monthly", "abschlag": 10.0}
        )
        assert not set(KONTAKT_FELDER) & set(result["data"])

    @pytest.mark.parametrize(
        ("feld", "wert", "code"),
        [
            ("portal_url", "http://unsicher.example.de", "portal_url_https"),
            ("portal_url", "javascript:alert(1)", "portal_url_https"),
            ("kuendigung_email", "keine-mail", "email_ungueltig"),
            ("notiz", "x" * 1001, "kontakt_zu_lang"),
        ],
    )
    async def test_invalid_entries_keep_the_form_open_with_an_error(self, hass, feld, wert, code):
        result = await _create(hass, {**FIRST, feld: wert})
        assert result["type"] is FlowResultType.FORM
        assert result["step_id"] == "user"
        assert result["errors"] == {feld: code}
        # what the user typed stays in the form
        gespeichert = {
            str(k): k.description["suggested_value"]
            for k in result["data_schema"].schema
            if k.description and "suggested_value" in k.description
        }
        assert gespeichert[feld] == wert

    async def test_reconfigure_sets_changes_and_clears_contact_data(self, hass, contract):
        _, _ = await contract.setup({**STROM, **KONTAKT})
        entry = contract.entry
        result = await hass.config_entries.flow.async_init(
            "tariffy", context={"source": "reconfigure", "entry_id": entry.entry_id}
        )
        start = _form_defaults(result)
        assert start["vertragsnummer"] == KONTAKT["vertragsnummer"]
        # the user empties the notes and breaks the link: the form refuses it
        kaputt = {**start, "portal_url": "http://x.de"}
        kaputt.pop("notiz")
        antwort = await hass.config_entries.flow.async_configure(result["flow_id"], kaputt)
        assert antwort["type"] is FlowResultType.FORM
        assert antwort["step_id"] == "reconfigure"
        assert antwort["errors"] == {"portal_url": "portal_url_https"}
        # a valid correction goes through; the emptied field is gone afterwards
        gut = {**start, "telefon": "0800 1"}
        gut.pop("notiz")
        antwort = await hass.config_entries.flow.async_configure(result["flow_id"], gut)
        assert antwort["step_id"] == "reconfigure_energie"
        antwort = await hass.config_entries.flow.async_configure(antwort["flow_id"], _form_defaults(antwort))
        assert antwort["type"] is FlowResultType.ABORT
        assert entry.data["telefon"] == "0800 1"
        assert "notiz" not in entry.data
        assert entry.data["portal_url"] == KONTAKT["portal_url"]


class TestSicherung:
    def _roh(self, **extra):
        return {
            "title": "Strom",
            "data": {**STROM, **KONTAKT, **extra},
            "options": {},
        }

    def test_the_contact_data_survive_a_round_trip(self):
        vertrag = backup.sanitize_contract(self._roh())
        for feld, wert in KONTAKT.items():
            assert vertrag["data"][feld] == wert

    def test_a_backup_without_the_new_fields_is_unchanged(self):
        roh = {"title": "Strom", "data": dict(STROM), "options": {}}
        assert backup.sanitize_contract(roh)["data"] == STROM

    @pytest.mark.parametrize("link", ["http://x.de", "javascript:alert(1)", "data:text/html,x", "ftp://x.de"])
    def test_an_unsafe_link_is_dropped_but_the_contract_is_kept(self, link):
        vertrag = backup.sanitize_contract(self._roh(portal_url=link))
        assert "portal_url" not in vertrag["data"]
        assert vertrag["data"]["vertragsnummer"] == KONTAKT["vertragsnummer"]
        assert vertrag["data"]["anbieter"] == STROM["anbieter"]

    def test_an_invalid_email_is_dropped_but_the_contract_is_kept(self):
        vertrag = backup.sanitize_contract(self._roh(kuendigung_email="kaputt"))
        assert "kuendigung_email" not in vertrag["data"]
        assert vertrag["data"]["telefon"] == KONTAKT["telefon"]

    def test_unknown_keys_are_still_dropped(self):
        vertrag = backup.sanitize_contract(self._roh(irgendwas="x"))
        assert "irgendwas" not in vertrag["data"]


class TestDatenschutz:
    async def test_the_diagnostics_hide_the_contact_data(self, hass, contract):
        entry, _ = await contract.setup({**STROM, **KONTAKT})
        text = str(await async_get_config_entry_diagnostics(hass, entry))
        for wert in KONTAKT.values():
            assert wert not in text
        assert set(KONTAKT_FELDER) <= set(TO_REDACT)

    @staticmethod
    def _payload(hass, entry, admin):
        (eintrag,) = [c for c in panel.async_contracts(hass, admin) if c["entry_id"] == entry.entry_id]
        return eintrag

    async def test_the_panel_sends_them_to_administrators_only(self, hass, contract):
        entry, _ = await contract.setup({**STROM, **KONTAKT, "kundennummer": "K-4711"})
        admin = self._payload(hass, entry, True)
        gast = self._payload(hass, entry, False)
        for feld, wert in {**KONTAKT, "kundennummer": "K-4711"}.items():
            assert admin[feld] == wert
            assert feld not in gast
        assert not any(wert in str(gast) for wert in KONTAKT.values())
        assert "K-4711" not in str(gast)

    async def test_a_contract_without_them_has_nothing_to_show(self, hass, contract):
        entry, _ = await contract.setup(dict(STROM))
        admin = self._payload(hass, entry, True)
        assert not any(feld in admin for feld in KONTAKT_FELDER)


class TestWebsocket:
    """Over the panel's own command: an administrator gets the contact data, any other user does not."""

    @staticmethod
    async def _contracts(client):
        await client.send_json_auto_id({"type": "tariffy/contracts"})
        reply = await client.receive_json()
        assert reply["success"], reply
        return reply["result"]["contracts"]

    async def test_admin_and_other_user(
        self, frontend_env, hass, contract, hass_ws_client, hass_read_only_access_token  # noqa: F811
    ):
        # the clients log in before the contract is set up (its frozen clock would make the tokens invalid)
        admin_client = await hass_ws_client(hass)
        gast_client = await hass_ws_client(hass, access_token=hass_read_only_access_token)
        await contract.setup({**STROM, **KONTAKT})
        (admin,) = await self._contracts(admin_client)
        (gast,) = await self._contracts(gast_client)
        assert admin["notiz"] == KONTAKT["notiz"]
        assert not any(feld in gast for feld in KONTAKT_FELDER)
