"""Verknuepfte Paperless-Dokumente eines Vertrags (nur Verweise, ueber Paperless-ngx Insights)."""

from __future__ import annotations

import json

import pytest

from custom_components.tariffy.diagnostics import async_get_config_entry_diagnostics

from .test_coordinator import STROM
from .test_panel import GOLDEN, frontend_env  # noqa: F401  (fixture)
from .test_reconfigure import _reconfigure

PL = "01PAPERLESS"
VERTRAG = {"paperless_entry": PL, "id": 1188, "titel": "EnBW Gasliefervertrag", "erstellt": "2026-10-13"}


async def _call(client, kind, **extra):
    await client.send_json_auto_id({"type": f"tariffy/{kind}", **extra})
    return await client.receive_json()


async def _contracts(client):
    await client.send_json_auto_id({"type": "tariffy/contracts"})
    return (await client.receive_json())["result"]["contracts"]


async def test_link_relabel_and_remove(frontend_env, contract, hass, hass_ws_client):  # noqa: F811
    client = await hass_ws_client()
    entry, _ = await contract.setup(STROM, **GOLDEN)
    values = {**VERTRAG, "bezeichnung": "  Vertrag  ", "web_url": "http://diskstation423p:8777/"}
    reply = await _call(client, "dokument_save", entry_id=entry.entry_id, values=values)
    assert reply["success"] is True
    assert entry.data["_dokumente"] == [
        {**VERTRAG, "bezeichnung": "Vertrag", "web_url": "http://diskstation423p:8777"}
    ]
    shown = (await _contracts(client))[0]["dokumente"]
    assert shown[0]["index"] == 0 and shown[0]["titel"] == "EnBW Gasliefervertrag"

    reply = await _call(client, "dokument_save", entry_id=entry.entry_id, index=0, values={**VERTRAG, "bezeichnung": ""})
    assert reply["success"] is True
    assert entry.data["_dokumente"] == [VERTRAG]  # empty label and no address: left out

    assert (await _call(client, "dokument_delete", entry_id=entry.entry_id, index=3))["error"]["code"] == "not_found"
    assert (await _call(client, "dokument_delete", entry_id=entry.entry_id, index=0))["success"] is True
    assert "_dokumente" not in entry.data
    assert (await _contracts(client))[0]["dokumente"] == []


async def test_newest_first_with_their_position(frontend_env, contract, hass, hass_ws_client):  # noqa: F811
    client = await hass_ws_client()
    alt = {**VERTRAG, "id": 5, "erstellt": "2025-01-02"}
    neu = {**VERTRAG, "id": 7, "erstellt": "2026-11-16"}
    entry, _ = await contract.setup({**STROM, "_dokumente": [alt, neu]}, **GOLDEN)
    shown = (await _contracts(client))[0]["dokumente"]
    assert [(d["id"], d["index"]) for d in shown] == [(7, 1), (5, 0)]


@pytest.mark.parametrize(
    ("values", "code"),
    [
        ({**VERTRAG, "paperless_entry": ""}, "invalid_entry"),
        ({**VERTRAG, "id": 0}, "invalid_id"),
        ({**VERTRAG, "id": "12"}, "invalid_id"),
        ({**VERTRAG, "titel": "   "}, "invalid_titel"),
        ({**VERTRAG, "titel": "x" * 301}, "invalid_titel"),
        ({**VERTRAG, "erstellt": "gestern"}, "invalid_erstellt"),
        ({**VERTRAG, "bezeichnung": "x" * 101}, "invalid_bezeichnung"),
        ({**VERTRAG, "web_url": "javascript" + ":alert(1)"}, "invalid_web_url"),
        ({**VERTRAG, "web_url": "ftp://nas/docs"}, "invalid_web_url"),
    ],
)
async def test_bad_input_is_refused(frontend_env, contract, hass, hass_ws_client, values, code):  # noqa: F811
    client = await hass_ws_client()
    entry, _ = await contract.setup(STROM, **GOLDEN)
    reply = await _call(client, "dokument_save", entry_id=entry.entry_id, values=values)
    assert reply["success"] is False and reply["error"]["code"] == code
    assert "_dokumente" not in entry.data


async def test_a_document_is_linked_only_once(frontend_env, contract, hass, hass_ws_client):  # noqa: F811
    client = await hass_ws_client()
    entry, _ = await contract.setup({**STROM, "_dokumente": [VERTRAG]}, **GOLDEN)
    reply = await _call(client, "dokument_save", entry_id=entry.entry_id, values={**VERTRAG, "bezeichnung": "Kopie"})
    assert reply["error"]["code"] == "duplicate"
    # the same document from another Paperless connection is a different document
    reply = await _call(client, "dokument_save", entry_id=entry.entry_id, values={**VERTRAG, "paperless_entry": "01OTHER"})
    assert reply["success"] is True


async def test_at_most_thirty(frontend_env, contract, hass, hass_ws_client):  # noqa: F811
    client = await hass_ws_client()
    viele = [{**VERTRAG, "id": n} for n in range(1, 31)]
    entry, _ = await contract.setup({**STROM, "_dokumente": viele}, **GOLDEN)
    reply = await _call(client, "dokument_save", entry_id=entry.entry_id, values={**VERTRAG, "id": 99})
    assert reply["error"]["code"] == "too_many"


async def test_non_admin_cannot_link(
    frontend_env, contract, hass, hass_ws_client, hass_read_only_access_token  # noqa: F811
):
    client = await hass_ws_client(hass, hass_read_only_access_token)
    entry, _ = await contract.setup(STROM, **GOLDEN)
    reply = await _call(client, "dokument_save", entry_id=entry.entry_id, values=VERTRAG)
    assert reply["error"]["code"] == "unauthorized"
    assert "_dokumente" not in entry.data


async def test_the_links_survive_editing_the_contract(frontend_env, contract, hass):  # noqa: F811
    entry, _ = await contract.setup({**STROM, "ende": "2026-12-31", "_dokumente": [VERTRAG]}, **GOLDEN)
    data = await _reconfigure(hass, entry, first={"tarif": "Neu"})
    assert data["tarif"] == "Neu"
    assert data["_dokumente"] == [VERTRAG]


PLAN = {"next_beginn": "2026-07-01", "next_ende": "2027-06-30", "next_anbieter": "Neu", "next_arbeitspreis": 0.25}
NEU = {"paperless_entry": PL, "id": 1301, "titel": "Neu Stromliefervertrag", "erstellt": "2026-06-02"}


async def test_at_a_switch_the_documents_go_with_the_old_term(contract, hass):
    """Documents belong to a term: the old ones go into the history, those for the next contract become current."""
    entry, _ = await contract.setup({**STROM, "_dokumente": [VERTRAG], "_dokumente_folge": [NEU]}, **GOLDEN, options=PLAN)
    await hass.async_block_till_done()
    assert entry.data["anbieter"] == "Neu"
    assert entry.data["_dokumente"] == [NEU]
    assert "_dokumente_folge" not in entry.data
    (term,) = entry.data["_historie"]
    assert term["anbieter"] == STROM["anbieter"] and term["dokumente"] == [VERTRAG]


async def test_a_switch_without_documents_leaves_none_behind(contract, hass):
    entry, _ = await contract.setup(STROM, **GOLDEN, options=PLAN)
    await hass.async_block_till_done()
    assert "_dokumente" not in entry.data
    assert "dokumente" not in entry.data["_historie"][0]


async def test_documents_for_the_next_contract_need_a_plan(frontend_env, contract, hass, hass_ws_client):  # noqa: F811
    client = await hass_ws_client()
    entry, _ = await contract.setup(STROM, **GOLDEN)
    reply = await _call(client, "dokument_save", entry_id=entry.entry_id, ziel="folge", values=NEU)
    assert reply["error"]["code"] == "no_plan"

    plan = {**PLAN, "next_beginn": "2027-01-01", "next_ende": "2027-12-31"}
    hass.config_entries.async_update_entry(entry, options=plan)
    reply = await _call(client, "dokument_save", entry_id=entry.entry_id, ziel="folge", values=NEU)
    assert reply["success"] is True
    assert entry.data["_dokumente_folge"] == [NEU]
    assert "_dokumente" not in entry.data  # not with the running contract
    shown = (await _contracts(client))[0]
    assert shown["dokumente"] == [] and shown["dokumente_folge"][0]["id"] == 1301

    # the same document may also belong to the running contract (a letter about both)
    assert (await _call(client, "dokument_save", entry_id=entry.entry_id, values=NEU))["success"] is True
    assert (await _call(client, "dokument_save", entry_id=entry.entry_id, ziel="folge", values=NEU))["error"]["code"] == "duplicate"

    reply = await _call(client, "dokument_delete", entry_id=entry.entry_id, ziel="folge", index=0)
    assert reply["success"] is True and "_dokumente_folge" not in entry.data


async def test_a_discarded_plan_takes_its_documents_along(frontend_env, contract, hass, hass_ws_client):  # noqa: F811
    client = await hass_ws_client()
    plan = {**PLAN, "next_beginn": "2027-01-01", "next_ende": "2027-12-31"}
    entry, _ = await contract.setup({**STROM, "_dokumente": [VERTRAG], "_dokumente_folge": [NEU]}, **GOLDEN, options=plan)
    assert entry.data["_dokumente_folge"] == [NEU]
    hass.config_entries.async_update_entry(entry, options={})  # the form without a switch date drops the plan
    await entry.runtime_data.async_refresh()
    assert "_dokumente_folge" not in entry.data
    assert entry.data["_dokumente"] == [VERTRAG]  # the running contract keeps its own
    assert (await _contracts(client))[0]["dokumente_folge"] == []


async def test_documents_of_an_earlier_term(frontend_env, contract, hass, hass_ws_client):  # noqa: F811
    client = await hass_ws_client()
    earlier = [{"anbieter": "Alt", "beginn": "2024-01-01", "ende": "2024-12-31", "dokumente": [VERTRAG]}]
    entry, _ = await contract.setup({**STROM, "_historie": earlier}, **GOLDEN)
    (term,) = (await _contracts(client))[0]["historie"]
    assert term["dokumente"][0]["index"] == 0 and term["dokumente"][0]["titel"] == VERTRAG["titel"]

    reply = await _call(client, "dokument_save", entry_id=entry.entry_id, ziel="laufzeit", laufzeit=0, values=NEU)
    assert reply["success"] is True
    assert entry.data["_historie"][0]["dokumente"] == [VERTRAG, NEU]
    assert entry.data["_historie"][0]["anbieter"] == "Alt"  # the term itself is untouched

    reply = await _call(client, "dokument_save", entry_id=entry.entry_id, ziel="laufzeit", laufzeit=3, values=NEU)
    assert reply["error"]["code"] == "not_found"

    for _ in range(2):
        assert (await _call(client, "dokument_delete", entry_id=entry.entry_id, ziel="laufzeit", laufzeit=0, index=0))["success"]
    assert "dokumente" not in entry.data["_historie"][0]


async def test_editing_an_earlier_term_keeps_its_documents(frontend_env, contract, hass, hass_ws_client):  # noqa: F811
    client = await hass_ws_client()
    earlier = [{"anbieter": "Alt", "beginn": "2024-01-01", "ende": "2024-12-31", "dokumente": [VERTRAG]}]
    entry, _ = await contract.setup({**STROM, "_historie": earlier}, **GOLDEN)
    values = {"beginn": "2024-01-01", "ende": "2024-12-31", "anbieter": "Alt GmbH", "abschlag": 40.0}
    await client.send_json_auto_id({"type": "tariffy/history_save", "entry_id": entry.entry_id, "index": 0, "values": values})
    reply = await client.receive_json()
    assert reply["success"] is True, reply
    assert entry.data["_historie"][0]["anbieter"] == "Alt GmbH"
    assert entry.data["_historie"][0]["dokumente"] == [VERTRAG]


async def test_archiving_takes_the_documents_along_and_restoring_brings_them_back(contract, hass):
    entry, _ = await contract.setup({**STROM, "_dokumente": [VERTRAG]}, today="2027-02-01")
    await entry.runtime_data.async_archive()
    assert "_dokumente" not in entry.data
    assert entry.data["_historie"][-1]["dokumente"] == [VERTRAG]
    await entry.runtime_data.async_restore()
    assert entry.data["_dokumente"] == [VERTRAG]
    assert entry.data.get("_historie") in (None, [])


async def test_a_renewal_puts_the_documents_into_the_old_term(frontend_env, contract, hass, hass_ws_client):  # noqa: F811
    from .test_renew import INSURANCE, NEW

    client = await hass_ws_client()
    entry, _ = await contract.setup({**INSURANCE, "_dokumente": [VERTRAG]}, **{**GOLDEN, "today": "2026-01-10"})
    await client.send_json_auto_id({"type": "tariffy/renew", "entry_id": entry.entry_id, "values": NEW})
    assert (await client.receive_json())["success"] is True
    assert "_dokumente" not in entry.data
    assert entry.data["_historie"][0]["dokumente"] == [VERTRAG]


def test_the_links_survive_a_backup():
    from custom_components.tariffy import backup

    raw = {"title": "Strom", "data": {
        **STROM,
        "_dokumente": [{**VERTRAG, "bezeichnung": "Vertrag"}],
        "_dokumente_folge": [NEU],
        "_historie": [{"anbieter": "Alt", "beginn": "2024-01-01", "ende": "2024-12-31", "dokumente": [VERTRAG]}],
    }}
    data = backup.sanitize_contract(raw)["data"]
    assert data["_dokumente"] == [{**VERTRAG, "bezeichnung": "Vertrag"}]
    assert data["_dokumente_folge"] == [NEU]
    assert data["_historie"][0]["dokumente"] == [VERTRAG]


async def test_diagnostics_do_not_show_the_titles(contract, hass):
    earlier = [{"anbieter": "Alt", "beginn": "2024-01-01", "ende": "2024-12-31", "dokumente": [{**VERTRAG, "titel": "Alter Vertrag"}]}]
    entry, _ = await contract.setup({**STROM, "_dokumente": [VERTRAG], "_historie": earlier}, **GOLDEN)
    result = json.dumps(await async_get_config_entry_diagnostics(hass, entry))
    assert "Gasliefervertrag" not in result and "Alter Vertrag" not in result
