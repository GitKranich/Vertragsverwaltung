"""Statistik eines Verbrauchsvertrags im Panel (tariffy-statistik.js) und die Werte, die sie vom Backend bekommt."""

from __future__ import annotations

from datetime import date
import json
from pathlib import Path
import re

import pytest

from custom_components.tariffy.panel import CONTRACT_FIELDS

ROOT = Path(__file__).parent.parent
FIXTURES = json.loads((ROOT / "tests" / "frontend" / "fixtures.json").read_text(encoding="utf-8"))
FRONTEND = ROOT / "custom_components" / "tariffy" / "frontend"
METERED = {"electricity", "electricity_ht_nt", "gas", "water"}
NEUE_FELDER = ("kosten_prognose_gesamt", "grundkosten_bisher", "grundkosten_gesamt")


def _metered():
    return [c for c in FIXTURES["contracts"] if c["sparte"] in METERED and c.get("prognose_real") is not None]


def test_the_panel_receives_the_new_values():
    for key in NEUE_FELDER:
        assert key in CONTRACT_FIELDS


def test_there_are_metered_contracts_to_check():
    assert len(_metered()) >= 3


@pytest.mark.parametrize("c", _metered(), ids=lambda c: c["title"])
def test_forecast_of_the_costs_matches_the_settlement(c):
    """Abschlaege ueber die Laufzeit minus Kosten bis Vertragsende (plus Neukundenbonus) ist die Prognose."""
    bonus = c.get("bonus") or 0
    assert c["jahreskosten"] - c["kosten_prognose_gesamt"] + bonus == pytest.approx(c["prognose_real"], abs=0.02)


@pytest.mark.parametrize("c", _metered(), ids=lambda c: c["title"])
def test_base_fees_are_part_of_the_costs(c):
    assert 0 <= c["grundkosten_bisher"] <= c["kosten_bisher"]
    assert c["grundkosten_bisher"] <= c["grundkosten_gesamt"] <= c["kosten_prognose_gesamt"]
    if not c.get("preisaenderungen") and not c.get("niederschlag_jahr"):
        monate = (date.fromisoformat(c["ende"]) - date.fromisoformat(c["beginn"])).days / 30.44
        assert c["grundkosten_gesamt"] == pytest.approx(c["grundpreis"] * monate, abs=0.02)


def test_the_module_is_loaded_and_used_in_the_details():
    panel = (FRONTEND / "tariffy-panel.js").read_text(encoding="utf-8")
    assert '"statistik"' in re.search(r"const MIXINS = \[[^\]]*\]", panel).group(0)
    assert "this._statSection(c)" in (FRONTEND / "tariffy-contracts.js").read_text(encoding="utf-8")


def test_every_text_of_the_statistics_exists_in_both_languages():
    code = (FRONTEND / "tariffy-statistik.js").read_text(encoding="utf-8")
    texts = (FRONTEND / "tariffy-i18n.js").read_text(encoding="utf-8")
    en, de = texts.split("\n  de: {", 1)
    keys = set(re.findall(r'this\._t\("([A-Za-z]+)"', code))
    assert {"secStats", "statSoFar", "statRest", "statTerms"} <= keys
    for key in keys:
        assert re.search(rf"\b{key}:", en), key
        assert re.search(rf"\b{key}:", de), key


# ------------------------------------------------------------------ tariffy/verlauf
from datetime import date as _date  # noqa: E402
from unittest.mock import patch  # noqa: E402

from .test_coordinator import STROM  # noqa: E402
from .test_panel import GOLDEN, frontend_env  # noqa: E402,F401  (fixture)


async def test_verlauf_command_answers_every_user(frontend_env, contract, hass, hass_ws_client, hass_read_only_access_token):  # noqa: F811
    client = await hass_ws_client(hass, hass_read_only_access_token)  # kein Administrator
    entry, d = await contract.setup(STROM, **GOLDEN)
    assert d["prognose_monate"], "die Prognose verteilt den Restverbrauch auf die Monate"
    assert sum(m["verbrauch"] for m in d["prognose_monate"]) == pytest.approx(
        d["verbrauch_hochgerechnet"] - d["verbrauch_bisher"], abs=0.05
    )

    async def _lesen(_hass, ids, von, bis, period):
        if period == "month":
            return [{_date(2025, 7, 1): 300.0, _date(2026, 6, 1): 250.0}]
        return [{_date(2026, 1, 1): 5.0, _date(2026, 1, 2): 6.0}]

    with patch("custom_components.tariffy.verlauf._lesen", _lesen):
        await client.send_json_auto_id({"type": "tariffy/verlauf", "entry_id": entry.entry_id})
        reply = await client.receive_json()
    assert reply["success"] is True
    result = reply["result"]
    assert result["zaehler"] is True
    assert result["monate"][0] == {"monat": "2025-07", "verbrauch": 300.0, "teil": True}
    assert result["tage"] == [{"tag": "2026-01-01", "verbrauch": 5.0}, {"tag": "2026-01-02", "verbrauch": 6.0}]
    assert result["prognose"] == d["prognose_monate"]

    await client.send_json_auto_id({"type": "tariffy/verlauf", "entry_id": "gibt-es-nicht"})
    assert (await client.receive_json())["error"]["code"] == "not_found"
