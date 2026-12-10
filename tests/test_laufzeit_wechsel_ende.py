"""The old term ends the day before the switch (taken over from weskona/tariffy 1.33.3, #140 there)."""

from __future__ import annotations

from .test_coordinator import STROM, TestTariffSwitch


async def test_the_old_term_ends_the_day_before_the_switch(contract):
    # the old contract is entered until 31 Dec, the next one starts on 1 Dec
    await contract.setup(
        STROM,
        today="2026-12-01",
        options={**TestTariffSwitch.OPTIONS, "next_beginn": "2026-12-01", "next_ende": "2026-12-31"},
    )
    (term,) = contract.entry.data["_historie"]
    assert term["ende"] == "2026-11-30"
    assert contract.entry.data["ende"] == "2026-12-31"  # the new contract keeps its own end


async def test_an_old_term_that_ended_before_the_switch_keeps_its_end(contract):
    await contract.setup(
        {**STROM, "ende": "2026-11-15"},
        today="2026-12-01",
        options={**TestTariffSwitch.OPTIONS, "next_beginn": "2026-12-01"},
    )
    (term,) = contract.entry.data["_historie"]
    assert term["ende"] == "2026-11-15"
