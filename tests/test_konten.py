"""Konten: Stammdaten, Pruefung, Panel nur fuer Administratoren, Objekte, Sicherung."""

from __future__ import annotations

from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.tariffy import konten, objekte
from custom_components.tariffy.const import DOMAIN
from custom_components.tariffy.panel import async_snapshot

from .test_coordinator import STROM
from .test_panel import frontend_env  # noqa: F401  (fixture)

COORDINATOR = "custom_components.tariffy.coordinator"
IBAN = "DE89370400440532013000"  # die Beispiel-IBAN aus ISO 13616
GIRO = {
    "name": "Girokonto",
    "kontoart": "giro",
    "bank": "Musterbank",
    "iban": "de89 3704 0044 0532 0130 00",
    "bic": "cobadeffxxx",
    "benutzername": "sascha",
    "zugang_hinweis": "Bitwarden: Musterbank",
    "online_banking": "https://banking.example.com/login",
    "notiz": "Gehaltskonto\nDispo 1000",
}


@pytest.fixture(autouse=True)
def _statistics():
    async def none(*_args, **_kwargs):
        return (None, None)

    async def nothing(*_args, **_kwargs):
        return None

    with (
        patch(f"{COORDINATOR}._get_latest_sum", none),
        patch(f"{COORDINATOR}._get_historic_value", none),
        patch(f"{COORDINATOR}._get_average_price", nothing),
    ):
        yield


async def _add(hass, title="Strom", data=None):
    entry = MockConfigEntry(domain=DOMAIN, title=title, data=data or STROM)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def _call(client, type_, **extra):
    await client.send_json_auto_id({"type": f"tariffy/{type_}", **extra})
    return await client.receive_json()


class TestPruefung:
    def test_iban_checksum(self):
        assert konten.iban_ok(IBAN)
        assert not konten.iban_ok("DE89370400440532013001")  # eine Ziffer falsch
        assert not konten.iban_ok("DE8937")

    def test_iban_masked(self):
        assert konten.iban_maskiert(IBAN) == "DE89 •••• 3000"

    def test_values_are_cleaned(self):
        konto = konten.pruefen(GIRO, None)
        assert konto["iban"] == IBAN
        assert konto["bic"] == "COBADEFFXXX"
        assert konto["notiz"] == "Gehaltskonto\nDispo 1000"  # mehrzeilig bleibt
        assert "objekt_id" not in konto  # ohne Objekte keine Zuordnung

    def test_empty_fields_are_not_stored(self):
        assert konten.pruefen({"name": "Depot", "kontoart": "depot", "bank": "  ", "iban": ""}, None) == {
            "name": "Depot",
            "kontoart": "depot",
        }

    @pytest.mark.parametrize(
        ("values", "code", "feld"),
        [
            ({"name": ""}, "invalid_name", "name"),
            ({"name": "x" * 81}, "invalid_name", "name"),
            ({"name": "A", "kontoart": "bitcoin"}, "invalid_kontoart", "kontoart"),
            ({"name": "A", "iban": "DE00370400440532013000"}, "invalid_iban", "iban"),
            ({"name": "A", "bic": "123"}, "invalid_bic", "bic"),
            ({"name": "A", "online_banking": "http://bank.example.com"}, "invalid_url", "online_banking"),
            ({"name": "A", "online_banking": "javascript:alert(1)"}, "invalid_url", "online_banking"),
            ({"name": "A", "bank": "x" * 81}, "too_long", "bank"),
            ({"name": "A", "icon": "<b>"}, "invalid_icon", "icon"),
            ({"name": "A", "waehrung": "Euro"}, "too_long", "waehrung"),
            ({"name": "A", "waehrung": "E1R"}, "invalid_waehrung", "waehrung"),
        ],
    )
    def test_invalid_values(self, values, code, feld):
        with pytest.raises(konten.KontoError) as err:
            konten.pruefen(values, None)
        assert (err.value.code, err.value.feld) == (code, feld)

    @pytest.mark.parametrize("text", ["Passwort: geheim", "PIN=1234", "kennwort : x", "TAN: 123456"])
    def test_no_secrets(self, text):
        with pytest.raises(konten.KontoError) as err:
            konten.pruefen({"name": "A", "zugang_hinweis": text}, None)
        assert err.value.code == "secret"

    def test_a_hint_where_the_password_is_is_fine(self):
        assert konten.pruefen({"name": "A", "zugang_hinweis": "Passwort im Bitwarden"}, None)["zugang_hinweis"]


class TestPanel:
    async def test_admin_creates_edits_and_deletes(self, frontend_env, hass: HomeAssistant, hass_ws_client, hass_storage):  # noqa: F811
        await _add(hass)
        client = await hass_ws_client()
        reply = await _call(client, "konto_save", **GIRO)
        assert reply["success"], reply
        konto_id = reply["result"]["konto_id"]
        store = konten.cached(hass)
        konto = store.get(konto_id)
        assert konto["iban"] == IBAN
        assert konto["objekt_id"] == objekte.cached(hass).default
        assert hass_storage[konten.STORE_KEY]["data"]["konten"][0]["id"] == konto_id

        reply = await _call(client, "konto_save", konto_id=konto_id, name="Giro neu", kontoart="giro")
        assert reply["success"]
        assert store.get(konto_id) == {
            "id": konto_id, "name": "Giro neu", "kontoart": "giro", "objekt_id": objekte.cached(hass).default,
        }

        reply = await _call(client, "konto_delete", konto_id=konto_id)
        assert reply["success"]
        assert store.items == []
        reply = await _call(client, "konto_delete", konto_id=konto_id)
        assert reply["error"]["code"] == "not_found"

    async def test_the_error_names_the_field(self, frontend_env, hass: HomeAssistant, hass_ws_client):  # noqa: F811
        await _add(hass)
        client = await hass_ws_client()
        reply = await _call(client, "konto_save", name="A", iban="DE00")
        assert reply["error"] == {"code": "invalid_iban", "message": "iban"}

    async def test_a_password_field_is_refused(self, frontend_env, hass: HomeAssistant, hass_ws_client):  # noqa: F811
        await _add(hass)
        client = await hass_ws_client()
        reply = await _call(client, "konto_save", name="A", passwort="geheim")
        assert not reply["success"]
        assert konten.cached(hass).items == []

    async def test_new_account_goes_into_the_chosen_property(self, frontend_env, hass, hass_ws_client):  # noqa: F811
        await _add(hass)
        zweit = await objekte.cached(hass).async_save_objekt(None, "Bahnhofstraße")
        client = await hass_ws_client()
        reply = await _call(client, "konto_save", name="Mietkonto", objekt_id=zweit)
        assert konten.cached(hass).get(reply["result"]["konto_id"])["objekt_id"] == zweit
        reply = await _call(client, "konto_save", name="X", objekt_id="gibt-es-nicht")
        assert reply["error"]["code"] == "invalid_objekt"

    async def test_only_administrators_get_the_accounts(self, frontend_env, hass: HomeAssistant):  # noqa: F811
        await _add(hass)
        await konten.cached(hass).async_save_konto(None, GIRO)
        assert async_snapshot(hass, admin=True)["konten"][0]["iban"] == IBAN
        assert async_snapshot(hass, admin=False)["konten"] == []

    async def test_users_cannot_change_accounts(self, frontend_env, hass, hass_ws_client, hass_admin_user):  # noqa: F811
        await _add(hass)
        hass_admin_user.groups = []
        client = await hass_ws_client()
        reply = await _call(client, "konto_save", name="A")
        assert reply["error"]["code"] == "unauthorized"


class TestObjekte:
    async def test_accounts_move_with_a_deleted_property(self, frontend_env, hass: HomeAssistant):  # noqa: F811
        await _add(hass)
        store = objekte.cached(hass)
        haus = store.default
        zweit = await store.async_save_objekt(None, "Ferienwohnung")
        konto_id = await konten.cached(hass).async_save_konto(None, {"name": "Konto", "objekt_id": zweit})
        with pytest.raises(objekte.ObjektError) as err:
            await store.async_delete(zweit)  # keine Vertraege, aber ein Konto: es braucht ein Ziel
        assert err.value.code == "has_contracts"
        await store.async_delete(zweit, haus)
        assert konten.cached(hass).get(konto_id)["objekt_id"] == haus

    async def test_stored_account_of_a_lost_property_shows_in_the_default(self, hass: HomeAssistant, hass_storage):
        hass_storage[konten.STORE_KEY] = {
            "version": 1, "key": konten.STORE_KEY,
            "data": {"konten": [
                {"id": "a", "name": "Alt", "kontoart": "giro", "objekt_id": "weg"},
                {"id": "b", "name": "", "kontoart": "giro"},  # unbrauchbar: uebersprungen
            ]},
        }
        await _add(hass)
        store = konten.cached(hass)
        assert [k["id"] for k in store.items] == ["a"]
        assert store.get("a")["objekt_id"] == objekte.cached(hass).default


class TestSicherung:
    async def test_accounts_travel_with_the_backup(self, frontend_env, hass, hass_ws_client):  # noqa: F811
        await _add(hass)
        client = await hass_ws_client()
        konto_id = (await _call(client, "konto_save", **GIRO))["result"]["konto_id"]
        saved = (await _call(client, "backup_export"))["result"]["backup"]
        assert saved["konten"][0]["iban"] == IBAN

        # vorhanden: nichts Neues
        reply = await _call(client, "backup_restore", backup=saved)
        assert "konten" not in reply["result"]

        await konten.cached(hass).async_delete(konto_id)
        reply = await _call(client, "backup_restore", backup=saved)
        assert reply["result"]["konten"] == ["Girokonto"]
        assert konten.cached(hass).get(konto_id)["iban"] == IBAN

    async def test_unsafe_account_in_a_backup_is_dropped(self, frontend_env, hass, hass_ws_client):  # noqa: F811
        await _add(hass)
        client = await hass_ws_client()
        saved = (await _call(client, "backup_export"))["result"]["backup"]
        saved["konten"] = [
            {"id": "x", "name": "Boese", "online_banking": "javascript:alert(1)"},
            {"id": "y", "name": "Gut", "kontoart": "tagesgeld"},
            "kein Konto",
        ]
        reply = await _call(client, "backup_restore", backup=saved)
        assert reply["result"]["konten"] == ["Gut"]
        assert konten.cached(hass).get("x") is None


async def test_backup_preview_names_the_accounts_it_would_create(frontend_env, hass, hass_ws_client):  # noqa: F811
    await _add(hass)
    client = await hass_ws_client()
    await _call(client, "konto_save", **GIRO)
    saved = (await _call(client, "backup_export"))["result"]["backup"]
    saved["konten"].append({"id": "neu", "name": "Tagesgeld", "kontoart": "tagesgeld"})
    reply = await _call(client, "backup_preview", backup=saved)
    assert reply["result"]["konten"] == ["Tagesgeld"]
