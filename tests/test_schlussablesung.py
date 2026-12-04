"""Schlussablesung: der an den Anbieter gemeldete Zaehlerstand eines Verbrauchsvertrags.

Er ergibt die Schlussrechnung der laufenden Laufzeit, geht beim Wechsel in die Historie und wird der
Anfangsstand des Folgevertrags."""

from __future__ import annotations

from unittest.mock import patch

import pytest

from custom_components.tariffy import coordinator as coord, schlussablesung

from .test_coordinator import SENSOR, SENSOR_NT, STROM
from .test_panel import GOLDEN, frontend_env  # noqa: F401  (fixture)

M = 30.44
LAUFZEIT = 364 / M  # 2026-01-01 bis 2026-12-31
OPTIONS = {
    "next_beginn": "2026-07-01",
    "next_ende": "2027-06-30",
    "next_anbieter": "Neuer Anbieter",
    "next_arbeitspreis": 0.25,
    "next_abschlag": 55.0,
}
ABLESUNG = {"datum": "2026-06-30", "zaehlerstand": 2400.0}


async def _call(client, kind, **extra):
    await client.send_json_auto_id({"type": f"tariffy/{kind}", **extra})
    return await client.receive_json()


# ------------------------------------------------------------------ Eingabe
def test_pruefen_checks_date_and_values():
    from datetime import date

    heute = date(2026, 7, 12)
    ok = schlussablesung.pruefen(STROM, {"datum": "2026-06-30", "zaehlerstand": "2400"}, heute)
    assert ok == {"datum": "2026-06-30", "zaehlerstand": 2400.0}
    for values, code in (
        ({"datum": "2026-07-13", "zaehlerstand": 1}, "schluss_zukunft"),
        ({"datum": "2025-12-31", "zaehlerstand": 1}, "schluss_vor_beginn"),
        ({"datum": "kaputt", "zaehlerstand": 1}, "invalid_datum"),
        ({"datum": "2026-06-30"}, "invalid_zaehlerstand"),
        ({"datum": "2026-06-30", "zaehlerstand": -1}, "invalid_zaehlerstand"),
    ):
        with pytest.raises(schlussablesung.SchlussFehler) as err:
            schlussablesung.pruefen(STROM, values, heute)
        assert err.value.code == code
    htnt = {**STROM, "sparte": "electricity_ht_nt"}
    with pytest.raises(schlussablesung.SchlussFehler) as err:
        schlussablesung.pruefen(htnt, {"datum": "2026-06-30", "zaehlerstand": 1}, heute)
    assert err.value.code == "invalid_zaehlerstand_nt"


# ------------------------------------------------------------------ Schlussrechnung
async def test_reading_gives_the_final_bill(frontend_env, contract, hass, hass_ws_client):  # noqa: F811
    client = await hass_ws_client()
    entry, vorher = await contract.setup(STROM, **GOLDEN)
    assert vorher["schlussablesung"] is None and vorher["schlussablesung_moeglich"] is True

    reply = await _call(client, "schluss_save", entry_id=entry.entry_id, values=ABLESUNG)
    assert reply["success"] is True
    await hass.async_block_till_done()
    d = entry.runtime_data.data

    assert entry.data["_schlussablesung"] == ABLESUNG
    assert d["schlussablesung"] == {**ABLESUNG, "zaehlerstand_nt": None}
    # gemeldeter Stand minus Stand am Vertragsbeginn
    assert d["schluss_verbrauch"] == pytest.approx(1400.0)
    assert d["schluss_methode"] == "anfangsstand"
    kosten = 1400 * 0.2977 + 11.51 * LAUFZEIT  # Grundpreis bis Vertragsende
    abschlaege = 40 * LAUFZEIT
    assert d["schluss_kosten"] == pytest.approx(kosten, abs=0.01)
    assert d["schluss_grundkosten"] == pytest.approx(11.51 * LAUFZEIT, abs=0.01)
    assert d["schluss_abschlaege"] == pytest.approx(abschlaege, abs=0.01)
    assert d["schluss_saldo"] == pytest.approx(abschlaege - kosten, abs=0.01)
    # die Schlussrechnung ersetzt die Hochrechnung zum Vertragsende
    assert d["prognose_real"] == pytest.approx(abschlaege - kosten, abs=0.01)
    assert d["kosten_prognose_gesamt"] == pytest.approx(kosten, abs=0.01)
    # der heutige Stand bleibt unveraendert
    assert d["verbrauch_bisher"] == pytest.approx(1481.17)
    # die Statistik meldet am Ablesedatum 1000: der gemeldete Stand weicht deutlich ab
    assert d["schluss_stand_statistik"] == pytest.approx(1000.0)
    assert d["schluss_hinweise"] == ["abweichung"]

    reply = await _call(client, "schluss_delete", entry_id=entry.entry_id)
    assert reply["success"] is True
    await hass.async_block_till_done()
    d = entry.runtime_data.data
    assert "_schlussablesung" not in entry.data
    assert d["schlussablesung"] is None and d["schluss_kosten"] is None
    assert d["prognose_real"] == pytest.approx(-495.29, abs=0.05)


async def test_save_errors(frontend_env, contract, hass, hass_ws_client):  # noqa: F811
    client = await hass_ws_client()
    entry, _ = await contract.setup(STROM, **GOLDEN)
    reply = await _call(client, "schluss_save", entry_id=entry.entry_id, values={"datum": "2026-08-01", "zaehlerstand": 1})
    assert reply["success"] is False and reply["error"]["code"] == "schluss_zukunft"
    reply = await _call(client, "schluss_delete", entry_id=entry.entry_id)
    assert reply["success"] is False and reply["error"]["code"] == "not_found"
    # ohne Zaehler gibt es keine Schlussablesung
    ohne = {k: v for k, v in STROM.items() if k != "verbrauch_sensor"}
    hass.config_entries.async_update_entry(entry, data=ohne)
    reply = await _call(client, "schluss_save", entry_id=entry.entry_id, values=ABLESUNG)
    assert reply["success"] is False and reply["error"]["code"] == "not_available"


async def test_suggestion_from_statistics(frontend_env, contract, hass, hass_ws_client):  # noqa: F811
    client = await hass_ws_client()
    entry, _ = await contract.setup(STROM, **GOLDEN)
    reply = await _call(client, "schluss_vorschlag", entry_id=entry.entry_id, datum="2026-06-30")
    assert reply["result"] == {"zaehlerstand": 1000.0, "zaehlerstand_nt": None}
    # heute: der aktuelle Stand
    reply = await _call(client, "schluss_vorschlag", entry_id=entry.entry_id, datum="2026-07-12")
    assert reply["result"]["zaehlerstand"] == pytest.approx(2481.17)


async def test_gas_reading_in_cubic_metres_is_billed_in_kwh(setup_contract):
    gas = {**STROM, "sparte": "gas", "arbeitspreis": 0.10, "brennwert": 11.0, "zustandszahl": 0.95,
           "_schlussablesung": ABLESUNG}
    _, d = await setup_contract(gas, **GOLDEN)
    assert d["schluss_verbrauch"] == pytest.approx(1400.0)  # m³
    assert d["schluss_kosten"] == pytest.approx(1400 * 11.0 * 0.95 * 0.10 + 11.51 * LAUFZEIT, abs=0.01)


async def test_dual_tariff_bills_each_register_with_its_price(setup_contract):
    htnt = {
        **STROM,
        "sparte": "electricity_ht_nt",
        "arbeitspreis_nt": 0.20,
        "verbrauch_sensor_nt": SENSOR_NT,
        "_schlussablesung": {"datum": "2026-06-30", "zaehlerstand": 1300.0, "zaehlerstand_nt": 780.0},
    }
    _, d = await setup_contract(
        htnt, today="2026-07-12",
        latest=(1350.0, 1350.0), offset=(1000.0, 1000.0),
        latest_nt=(800.0, 800.0), offset_nt=(500.0, 500.0),
        sensor_states={SENSOR: "1350", SENSOR_NT: "800"},
    )
    assert d["schluss_verbrauch_ht"] == pytest.approx(300.0)
    assert d["schluss_verbrauch_nt"] == pytest.approx(280.0)
    assert d["schluss_verbrauch"] == pytest.approx(580.0)
    assert d["schluss_kosten"] == pytest.approx(300 * 0.2977 + 280 * 0.20 + 11.51 * LAUFZEIT, abs=0.01)


async def test_price_change_splits_the_reading_at_the_date(contract):
    def _historic(_hass, _entity_id, at_date):
        async def _value():
            return (1800.0, 1800.0) if str(at_date) == "2026-04-01" else (1000.0, 1000.0)
        return _value()

    data = {**STROM, "_preisaenderungen": [{"datum": "2026-04-01", "arbeitspreis": 0.35}], "_schlussablesung": ABLESUNG}
    with patch(f"{coord.__name__}._get_historic_value", _historic):
        _, d = await contract.setup(data, **GOLDEN)
    # bis zur Preisaenderung 800 (Statistik), danach bis zum gemeldeten Stand 600
    assert d["schluss_kosten"] == pytest.approx(800 * 0.2977 + 600 * 0.35 + 11.51 * LAUFZEIT, abs=0.01)
    assert d["schluss_abschlaege"] == pytest.approx(40 * LAUFZEIT, abs=0.01)


async def test_meter_swapped_in_the_term_uses_consumption_since_the_reading(setup_contract):
    # Zaehler im Juni getauscht: der neue zeigt 600, die Summenstatistik zaehlt durch
    _, d = await setup_contract(
        {**STROM, "_schlussablesung": {"datum": "2026-07-05", "zaehlerstand": 550.0}},
        today="2026-07-12", latest=(2481.17, 600.0), offset=(1000.0, 1000.0), sensor_states={SENSOR: "600"},
    )
    bisher = d["verbrauch_bisher"]
    assert bisher is not None
    assert d["schluss_verbrauch"] == pytest.approx(bisher - 50.0)
    assert d["schluss_methode"] == "seit_ablesung"
    assert "zaehlerwechsel" in d["schluss_hinweise"]


# ------------------------------------------------------------------ Wechsel
async def test_switch_takes_the_reading_into_history_and_as_start_value(contract):
    await contract.setup(
        {**STROM, "_schlussablesung": ABLESUNG},
        today="2026-06-30", options=dict(OPTIONS),
        latest=(2400.0, 2400.0), offset=(1000.0, 1000.0), sensor_states={SENSOR: "2400"},
    )
    vorher = contract.entry.runtime_data.data
    contract.values["latest"] = (2481.17, 2481.17)
    contract.hass.states.async_set(SENSOR, "2481.17")
    d = await contract.advance_to("2026-07-12")
    entry = contract.entry

    assert entry.data["anbieter"] == "Neuer Anbieter"
    term = entry.data["_historie"][-1]
    assert term["verbrauch"] == pytest.approx(1400.0)
    assert term["zaehlerstand_ende"] == 2400.0
    assert term["ablesedatum"] == "2026-06-30"
    assert term["quelle"] == "ablesung"
    assert term["kosten"] == pytest.approx(vorher["schluss_kosten"], abs=0.01)
    assert term["abschlag_gezahlt"] == pytest.approx(vorher["schluss_abschlaege"], abs=0.01)
    assert term["saldo"] == pytest.approx(vorher["schluss_saldo"], abs=0.01)
    assert entry.data["verbrauch_letzte_laufzeit"] == pytest.approx(1400.0)
    assert entry.data["verbrauch_letzte_laufzeit_monate"] == pytest.approx(180 / M, abs=0.01)

    # der gemeldete Stand ist der Anfangsstand des Folgevertrags; die Ablesung selbst geht nicht mit
    assert entry.data["verbrauch_start_wert"] == 2400.0
    assert "_schlussablesung" not in entry.data
    assert d["startwert_quelle"] == {"art": "schlussablesung", "datum": "2026-06-30"}
    assert d["verbrauch_bisher"] == pytest.approx(81.17)
    assert d["schlussablesung"] is None


async def test_cold_start_switch_uses_the_reading(setup_contract):
    entry, d = await setup_contract(
        {**STROM, "_schlussablesung": ABLESUNG}, options=dict(OPTIONS), **GOLDEN,
    )
    assert entry.data["anbieter"] == "Neuer Anbieter"
    assert entry.data["_historie"][-1]["verbrauch"] == pytest.approx(1400.0)
    assert entry.data["verbrauch_letzte_laufzeit"] == pytest.approx(1400.0)
    assert entry.data["verbrauch_start_wert"] == 2400.0
    assert d["verbrauch_bisher"] == pytest.approx(81.17)


async def test_dual_tariff_switch_carries_both_registers(setup_contract):
    htnt = {
        **STROM,
        "sparte": "electricity_ht_nt",
        "arbeitspreis_nt": 0.20,
        "verbrauch_sensor_nt": SENSOR_NT,
        "_schlussablesung": {"datum": "2026-06-30", "zaehlerstand": 1300.0, "zaehlerstand_nt": 780.0},
    }
    entry, d = await setup_contract(
        htnt, today="2026-07-12", options=dict(OPTIONS),
        latest=(1350.0, 1350.0), offset=(1000.0, 1000.0),
        latest_nt=(800.0, 800.0), offset_nt=(500.0, 500.0),
        sensor_states={SENSOR: "1350", SENSOR_NT: "800"},
    )
    assert entry.data["verbrauch_start_wert"] == 1300.0
    assert entry.data["verbrauch_start_wert_nt"] == 780.0
    assert d["verbrauch_bisher_ht"] == pytest.approx(50.0)
    assert d["verbrauch_bisher_nt"] == pytest.approx(20.0)


async def test_other_meter_in_the_next_contract_gets_no_start_value(setup_contract):
    entry, _ = await setup_contract(
        {**STROM, "_schlussablesung": ABLESUNG},
        options={**OPTIONS, "next_verbrauch_sensor": "sensor.neuer_zaehler"}, **GOLDEN,
    )
    assert entry.data["verbrauch_sensor"] == "sensor.neuer_zaehler"
    assert "verbrauch_start_wert" not in entry.data
    assert "_startwert_quelle" not in entry.data


async def test_start_value_above_the_meter_falls_back_to_statistics(setup_contract):
    _, d = await setup_contract({**STROM, "verbrauch_start_wert": 5000.0}, **GOLDEN)
    assert d["verbrauch_bisher"] == pytest.approx(1481.17)
    assert d["startwert_zu_hoch"] is True


async def test_edited_start_value_is_no_longer_marked_as_taken_over(setup_contract):
    data = {**STROM, "verbrauch_start_wert": 1100.0,
            "_startwert_quelle": {"art": "schlussablesung", "datum": "2025-12-31", "wert": 1000.0}}
    _, d = await setup_contract(data, **GOLDEN)
    assert d["startwert"] == 1100.0
    assert d["startwert_quelle"] is None


# ------------------------------------------------------------------ Historie
async def test_history_term_consumption_from_its_final_reading(frontend_env, contract, hass, hass_ws_client):  # noqa: F811
    client = await hass_ws_client()
    vorher = {"beginn": "2024-01-01", "ende": "2024-12-31", "verbrauch": 1, "zaehlerstand_ende": 400.0}
    entry, _ = await contract.setup({**STROM, "_historie": [vorher]}, **GOLDEN)
    werte = {"beginn": "2025-01-01", "ende": "2025-12-31", "arbeitspreis": 0.3, "zaehlerstand_ende": 1000}
    reply = await _call(client, "history_calc", entry_id=entry.entry_id, values=werte)
    # Anfangsstand: der Endstand der Laufzeit davor
    assert reply["result"]["values"]["verbrauch"] == pytest.approx(600.0)
    assert reply["result"]["source"] == "ablesung"
    # ohne Laufzeit davor: der Stand der Statistik am Beginn (1000)
    reply = await _call(client, "history_calc", entry_id=entry.entry_id,
                        values={**werte, "beginn": "2025-03-01", "zaehlerstand_ende": 1500})
    assert reply["result"]["values"]["verbrauch"] == pytest.approx(500.0)

    reply = await _call(client, "history_save", entry_id=entry.entry_id, values=werte)
    assert reply["success"] is True
    term = entry.data["_historie"][reply["result"]["index"]]
    assert term["zaehlerstand_ende"] == 1000.0 and term["verbrauch"] == pytest.approx(600.0)


async def test_history_reading_becomes_start_value_of_the_running_contract(
    frontend_env, contract, hass, hass_ws_client  # noqa: F811
):
    client = await hass_ws_client()
    entry, _ = await contract.setup(STROM, **GOLDEN)
    werte = {"beginn": "2025-01-01", "ende": "2025-12-31", "zaehlerstand_ende": 900}
    reply = await _call(client, "history_save", entry_id=entry.entry_id, values=werte, startwert=True)
    assert reply["success"] is True and reply["result"]["startwert"] is True
    await hass.async_block_till_done()
    d = entry.runtime_data.data
    assert entry.data["verbrauch_start_wert"] == 900.0
    assert d["startwert_quelle"] == {"art": "schlussablesung", "datum": "2025-12-31"}
    assert d["verbrauch_bisher"] == pytest.approx(2481.17 - 900)

    # eine Laufzeit, die nicht an den Vertrag anschliesst, taugt nicht als Anfangsstand
    alt = {"beginn": "2024-01-01", "ende": "2024-06-30", "zaehlerstand_ende": 300}
    reply = await _call(client, "history_save", entry_id=entry.entry_id, values=alt, startwert=True)
    assert reply["success"] is False and reply["error"]["code"] == "startwert_nicht_moeglich"
    assert entry.data["verbrauch_start_wert"] == 900.0
