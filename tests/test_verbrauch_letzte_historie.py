"""Own consumption of the last term in the history beats the frozen value (taken over from weskona/tariffy, #126 there)."""

import pytest

from custom_components.tariffy.abschlaege import verbrauch_letzte_laufzeit_aus_historie as pick


def test_own_value_wins_with_months():
    hist = [
        {"beginn": "2025-10-01", "ende": "2026-04-30", "verbrauch": 905.0, "eigene": ["verbrauch"]},
        {"beginn": "2026-05-01", "ende": "2026-07-31", "verbrauch": 11.0, "eigene": ["verbrauch"]},
    ]
    assert pick(hist) == (11.0, round(92 / 30.44, 2))


def test_automatic_value_is_not_used():
    hist = [{"beginn": "2026-05-01", "ende": "2026-07-31", "verbrauch": 11.0, "eigene": []}]
    assert pick(hist) is None


def test_empty_or_invalid_history():
    assert pick(None) is None
    assert pick([]) is None
    assert pick(["x"]) is None
    assert pick([{"eigene": ["verbrauch"], "verbrauch": 0}]) is None


def test_missing_dates_gives_no_months():
    assert pick([{"eigene": ["verbrauch"], "verbrauch": 5.0}]) == (5.0, None)


def test_the_latest_term_counts_even_out_of_order():
    hist = [
        {"beginn": "2026-05-01", "ende": "2026-07-31", "verbrauch": 11.0, "eigene": ["verbrauch"]},
        {"beginn": "2025-10-01", "ende": "2026-04-30", "verbrauch": 905.0, "eigene": ["verbrauch"]},
    ]
    assert pick(hist)[0] == 11.0


async def test_the_recommended_instalment_uses_the_own_value(setup_contract):
    """The frozen value is the whole meter reading (statistics did not reach the start); the own value of the last
    term in the history wins, with the real length of that term."""
    from .test_coordinator import STROM

    data = {
        **STROM,
        "verbrauch_letzte_laufzeit": 5101.0,
        "verbrauch_letzte_laufzeit_monate": 12,
        "_historie": [{"beginn": "2025-01-01", "ende": "2025-06-30", "verbrauch": 1200.0, "eigene": ["verbrauch"]}],
    }
    _, d = await setup_contract(data)
    monate = round(181 / 30.44, 2)
    assert d["verbrauch_letzte_laufzeit"] == 1200.0
    assert d["empfohlener_abschlag"] == pytest.approx((1200 * 0.2977 + 11.51 * monate) / monate, abs=0.01)


async def test_without_an_own_value_the_frozen_value_counts(setup_contract):
    from .test_coordinator import STROM

    data = {**STROM, "verbrauch_letzte_laufzeit": 3000.0, "verbrauch_letzte_laufzeit_monate": 12,
            "_historie": [{"beginn": "2025-01-01", "ende": "2025-12-31", "verbrauch": 2900.0, "eigene": []}]}
    _, d = await setup_contract(data)
    assert d["empfohlener_abschlag"] == pytest.approx((3000 * 0.2977 + 11.51 * 12) / 12, abs=0.01)
