"""What a contract keeps when the next contract takes over: car details, contact data and the note."""

from __future__ import annotations

import pytest

from custom_components.tariffy.kontakt import KONTAKT_FELDER

KFZ = {"sf_haftpflicht": "SF 12", "kasko": "full", "sf_kasko": "SF 10", "sb_teilkasko": 150, "sb_vollkasko": 300,
       "kennzeichen": "LB-X 1", "km_pro_jahr": 15000}
KONTAKT = {"vertragsnummer": "V-1", "portal_url": "https://portal.example.de", "kuendigung_email": "a@example.de",
           "kuendigung_post": "Postfach 1", "telefon": "+49 711 1", "notiz": "Rabattschutz"}
VERTRAG = {
    "sparte": "insurance", "versicherungsart": "car", "anbieter": "Versicherung A", "tarif": "Basis", "abschlag": 50.0,
    "zahlweise": "monthly", "beginn": "2026-01-01", "ende": "2026-12-31", "erinnerung_monate": "0", **KFZ, **KONTAKT,
}


async def _switch(contract, data=VERTRAG, **options):
    await contract.setup(data, today="2027-01-01", options={"next_beginn": "2027-01-01", "next_abschlag": 55.0, **options})
    neu = contract.entry.data
    assert neu["abschlag"] == 55.0  # the switch took place
    return neu


@pytest.mark.parametrize("anbieter", [{}, {"next_anbieter": "Versicherung A"}, {"next_anbieter": " versicherung a "}])
async def test_the_same_provider_keeps_everything(contract, anbieter):
    neu = await _switch(contract, **anbieter)
    for feld, wert in {**KFZ, **KONTAKT}.items():
        assert neu[feld] == wert, feld


async def test_another_provider_keeps_the_car_and_the_note_only(contract):
    neu = await _switch(contract, next_anbieter="Versicherung B")
    for feld, wert in KFZ.items():
        assert neu[feld] == wert, feld
    assert {feld: neu[feld] for feld in KONTAKT_FELDER if feld in neu} == {"notiz": KONTAKT["notiz"]}


async def test_a_contract_without_contact_data_gets_none(contract):
    ohne = {k: v for k, v in VERTRAG.items() if k not in KONTAKT}
    neu = await _switch(contract, ohne)
    assert not any(feld in neu for feld in KONTAKT_FELDER)
