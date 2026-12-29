"""E-07: rewards, economy and bank (F-19, F-22, F-37).

Engine side: the finishing order, places and victory (T-19.2.1) and the
per-seat beaten/taken counts (T-19.3.4). Meta side: chips from cards,
Deny, boss rewards, the victory offer, the shop stock and the bank
(durak_meta/economy.py, durak_meta/bank.py).
"""

from __future__ import annotations

import pytest

from durak_engine.simulate import play_random_game


# -- T-19.2.1: finishing order, places and victory ----------------------


def test_outcome_requires_a_finished_game():
    from durak_engine.game import Game

    game = Game(seed=1, n_players=2)
    with pytest.raises(ValueError):
        game.outcome


@pytest.mark.parametrize("seed", [0, 1, 2, 3, 4])
@pytest.mark.parametrize("n_players", [2, 4])
def test_outcome_places_and_victory(seed, n_players):
    game = play_random_game(seed, n_players)
    outcome = game.outcome
    st = game.state
    # The order is the engine's: seats out first, the durak last.
    assert outcome.finishing_order == tuple(st.finishing_order)
    assert outcome.durak == st.durak
    # Victory = first out (S-19.2).
    assert outcome.winner == outcome.finishing_order[0]
    assert outcome.place(outcome.winner) == 1
    # Every seat finished exactly once; places are 1..n.
    assert sorted(outcome.finishing_order) == list(range(n_players))
    places = [outcome.place(seat) for seat in range(n_players)]
    assert sorted(places) == list(range(1, n_players + 1))
    # The durak sits last (or there is no durak when everyone got out).
    if outcome.durak is not None:
        assert outcome.place(outcome.durak) == n_players


# -- T-19.3.4: cards beaten and taken per seat ---------------------------


@pytest.mark.parametrize("seed", [0, 1, 2])
@pytest.mark.parametrize("n_players", [2, 4])
def test_beaten_and_taken_counts_match_the_log(seed, n_players):
    game = play_random_game(seed, n_players)
    st = game.state
    assert len(st.beaten) == n_players
    assert len(st.taken) == n_players
    defend_events = [e for e in game.events if e["type"] == "defend"]
    take_events = [e for e in game.events if e["type"] == "take"]
    # Every defence card beats one attack for its player; every take logs
    # its card count for the taker (T-19.3.4).
    for seat in range(n_players):
        assert st.beaten[seat] == sum(1 for e in defend_events if e["seat"] == seat)
        assert st.taken[seat] == sum(
            e["count"] for e in take_events if e["seat"] == seat
        )
    # A played match beats and takes cards.
    assert sum(st.beaten) + sum(st.taken) > 0


def test_counts_start_at_zero():
    from durak_engine.game import Game

    game = Game(seed=7, n_players=4)
    assert game.state.beaten == [0, 0, 0, 0]
    assert game.state.taken == [0, 0, 0, 0]


# -- T-37.1.1: item values ------------------------------------------------


def test_item_values_match_the_spec():
    # Section 1: Common 2, Uncommon 3, Rare 5, Legendary 8 - the Deny
    # button pays the value (of the best item offered).
    from durak_meta.items import CATALOG

    expected = {"Common": 2, "Uncommon": 3, "Rare": 5, "Legendary": 8}
    for item in CATALOG.values():
        assert item.value == expected[item.rarity]


# -- T-19.3.1: chips from cards beaten and taken --------------------------


def test_chips_from_cards():
    from durak_meta.economy import chips_from_cards

    assert chips_from_cards(0, 0) == 0
    assert chips_from_cards(3, 2) == 5
    assert chips_from_cards(4, 0) == 4
    assert chips_from_cards(0, 6) == 6


@pytest.mark.parametrize("seed", [0, 1])
def test_chips_from_a_real_match(seed):
    # The engine's counts feed the chip rate directly (T-19.3.1 + T-19.3.4).
    from durak_meta.economy import chips_from_cards

    game = play_random_game(seed, 2)
    st = game.state
    chips = chips_from_cards(st.beaten[0], st.taken[0])
    assert chips == st.beaten[0] + st.taken[0]
    assert chips >= 0


# -- T-37.1.2: Deny everywhere an item is given or offered ----------------


def test_deny_pays_the_best_item():
    from durak_meta.economy import deny_payout
    from durak_meta.items import CATALOG

    common = CATALOG["peek"]  # value 2
    legendary = CATALOG["open_book"]  # value 8
    assert deny_payout([]) == 0
    assert deny_payout([common]) == 2
    assert deny_payout([common, legendary]) == 8
    assert deny_payout([legendary, common]) == 8


# -- T-37.2.1: boss bonus chips ---------------------------------------------


def test_boss_bonus_matches_the_spec_examples():
    from durak_meta.economy import boss_bonus_chips

    # Section 5: a win against the tier-1 duel (1 opponent, 2 items)
    # pays 20; against a 7-opponent horde carrying 7 items, 105.
    assert boss_bonus_chips([0, 1], 0, {1: 2}) == 10 * 1 + 5 * 2
    horde = [0] + list(range(1, 8))
    assert boss_bonus_chips(horde, 0, {s: 1 for s in range(1, 8)}) == 10 * 7 + 5 * 7


def test_boss_bonus_surviving_and_winning():
    from durak_meta.economy import boss_bonus_chips

    # Surviving in second of three: one opponent (the durak) below.
    assert boss_bonus_chips([1, 0, 2], 0, {1: 1, 2: 3}) == 10 + 5 * 3
    # Winning: every opponent finished below.
    assert boss_bonus_chips([0, 1, 2], 0, {1: 2, 2: 0}) == 10 * 2 + 5 * 2
    # The durak sits last: nobody finished below.
    assert boss_bonus_chips([1, 0, 2], 2, {0: 4, 1: 1}) == 0


def test_boss_bonus_requires_the_seat_to_finish():
    from durak_meta.economy import boss_bonus_chips

    with pytest.raises(ValueError):
        boss_bonus_chips([0, 1], 5, {})


# -- T-37.2.2: a boss win's item choice -------------------------------------


def test_win_item_choice_shape():
    import random

    from durak_meta.economy import win_item_choice
    from durak_meta.items import CATALOG

    rng = random.Random(0)
    party = [CATALOG["peek"], CATALOG["open_book"]]
    a, b = win_item_choice(rng, party)
    assert a in party  # the party's pick
    assert b.rarity in ("Common", "Legendary")  # the 50/50 pick


def test_win_item_choice_never_offers_a_held_party_item():
    import random

    from durak_meta.economy import win_item_choice
    from durak_meta.items import CATALOG

    rng = random.Random(1)
    party = [CATALOG["peek"], CATALOG["snoop"]]
    mine = [CATALOG["peek"]]
    for _ in range(20):
        a, _b = win_item_choice(rng, party, my_items=mine)
        assert a.id == "snoop"  # peek is held, so only snoop is eligible
    # With stacking the held item is eligible again.
    seen = set()
    for _ in range(50):
        a, _b = win_item_choice(rng, party, my_items=mine, stacking=True)
        seen.add(a.id)
    assert seen == {"peek", "snoop"}


def test_win_item_choice_deny_pays_the_better():
    import random

    from durak_meta.economy import deny_payout, win_item_choice
    from durak_meta.items import CATALOG

    rng = random.Random(2)
    a, b = win_item_choice(rng, [CATALOG["open_book"]])  # a Legendary party item
    assert a.id == "open_book"
    assert deny_payout([a, b]) == max(a.value, b.value)


def test_win_item_choice_fallback_when_all_held():
    import random

    from durak_meta.economy import win_item_choice
    from durak_meta.items import CATALOG

    rng = random.Random(3)
    a, b = win_item_choice(rng, [CATALOG["peek"]], my_items=list(CATALOG.values()))
    assert a.id != b.id  # distinct even in the fallback
    assert a.rarity in ("Common", "Legendary")
    assert b.rarity in ("Common", "Legendary")


# -- T-19.2.2: weighted item offers of distinct items -----------------------


def test_victory_offer_is_distinct_and_weighted():
    import random
    from collections import Counter

    from durak_meta.economy import victory_offer

    rng = random.Random(0)
    offer = victory_offer(rng)
    assert len(offer) == 3
    assert len({item.id for item in offer}) == 3  # distinct

    # Over many single-item offers the rarity mix follows the weights:
    # commons outweigh legendaries.
    counts = Counter()
    rng = random.Random(1)
    for _ in range(400):
        for item in victory_offer(rng, count=1):
            counts[item.rarity] += 1
    assert counts["Common"] > counts["Legendary"]
    assert counts["Uncommon"] > counts["Legendary"]


def test_victory_offer_exclude():
    import random

    from durak_meta.economy import victory_offer
    from durak_meta.items import CATALOG

    rng = random.Random(2)
    offer = victory_offer(rng, exclude=["peek", "snoop"])
    assert all(item.id not in ("peek", "snoop") for item in offer)
    # Excluding everything but one offers just that one.
    rest = [item.id for item in CATALOG.values() if item.id != "peek"]
    offer = victory_offer(rng, exclude=rest)
    assert [item.id for item in offer] == ["peek"]


# -- T-19.3.2: the shop between encounters ----------------------------------


def test_shop_stock_two_priced_items():
    import random

    from durak_meta.economy import RARITY_PRICES, shop_stock

    rng = random.Random(0)
    stock = shop_stock(rng)
    assert len(stock) == 2
    assert len({item.id for item, _ in stock}) == 2  # distinct
    for item, price in stock:
        assert price == RARITY_PRICES[item.rarity]
    # Section 5: prices 3, 5, 8, 12; Deny values 2, 3, 5, 8 are about
    # two thirds of them.
    assert sorted(RARITY_PRICES.values()) == [3, 5, 8, 12]
    from durak_meta.items import RARITY_VALUES

    assert sorted(RARITY_VALUES.values()) == [2, 3, 5, 8]


def test_shop_stock_exclude_and_count():
    import random

    from durak_meta.economy import shop_stock

    rng = random.Random(1)
    stock = shop_stock(rng, count=3, exclude=["peek"])
    assert len(stock) == 3
    assert all(item.id != "peek" for item, _ in stock)


# -- T-22.1.1: the bank field in the profile record -------------------------


def test_profile_roundtrip(tmp_path):
    from durak_meta.bank import Profile

    path = str(tmp_path / "p.json")
    Profile(name="Ana", bank=12, wallet=5).save(path)
    loaded = Profile.load(path)
    assert (loaded.name, loaded.bank, loaded.wallet) == ("Ana", 12, 5)


def test_profile_defaults_and_missing(tmp_path):
    from durak_meta.bank import Profile

    profile = Profile()
    assert (profile.name, profile.bank, profile.wallet) == ("Player", 0, 0)
    with pytest.raises(FileNotFoundError):
        Profile.load(str(tmp_path / "nope.json"))


def test_save_leaves_no_temp_litter(tmp_path):
    import os

    from durak_meta.bank import Profile

    path = str(tmp_path / "p.json")
    Profile(bank=1, wallet=2).save(path)
    assert sorted(os.listdir(tmp_path)) == ["p.json"]


# -- T-22.1.2: deposit and withdraw -----------------------------------------


def test_deposit_and_withdraw(tmp_path):
    from durak_meta.bank import Profile

    path = str(tmp_path / "p.json")
    profile = Profile(bank=0, wallet=10)
    profile.save(path)
    profile.deposit(4, path)
    assert (profile.bank, profile.wallet) == (4, 6)
    assert Profile.load(path).bank == 4  # the save landed
    profile.withdraw(4, path)
    assert (profile.bank, profile.wallet) == (0, 10)
    assert Profile.load(path).wallet == 10


def test_deposit_withdraw_validation(tmp_path):
    from durak_meta.bank import BankError, Profile

    path = str(tmp_path / "p.json")
    profile = Profile(bank=2, wallet=3)
    profile.save(path)
    with pytest.raises(BankError):
        profile.deposit(-1, path)
    with pytest.raises(BankError):
        profile.deposit(4, path)  # the wallet holds 3
    with pytest.raises(BankError):
        profile.withdraw(3, path)  # the bank holds 2
    assert (profile.bank, profile.wallet) == (2, 3)  # nothing moved
    reloaded = Profile.load(path)
    assert (reloaded.bank, reloaded.wallet) == (2, 3)


# -- T-22.1.3: crash-safe transfers ------------------------------------------


def test_crash_at_every_write_point_conserves_chips(tmp_path):
    # S-22.1: a crash at every write point of 100 deposits and 100
    # withdrawals - chips never lost or duplicated. The write points of
    # Profile.save: mkstemp (before any write), the file fsync, the
    # replace, and the directory fsync (after it).
    import os
    from unittest import mock

    from durak_meta import bank as bank_module
    from durak_meta.bank import Profile

    path = str(tmp_path / "p.json")
    Profile(name="Player", bank=7, wallet=5).save(path)
    total = 12

    class InjectedCrash(BaseException):
        pass

    def crash_at(point):
        if point == "mkstemp":
            return mock.patch.object(
                bank_module.tempfile, "mkstemp", side_effect=InjectedCrash
            )
        if point == "fsync_file":
            # The file fsync fails: the temp write is removed, the old
            # record stays.
            return mock.patch.object(
                bank_module.os, "fsync", side_effect=[InjectedCrash()]
            )
        if point == "replace":
            return mock.patch.object(
                bank_module.os, "replace", side_effect=InjectedCrash
            )
        # fsync_dir: the file fsync succeeds, the directory fsync fails -
        # the replace already landed, so the new record is on disk.
        return mock.patch.object(
            bank_module.os, "fsync", side_effect=[None, InjectedCrash()]
        )

    points = ["mkstemp", "fsync_file", "replace", "fsync_dir"]
    for step in range(200):  # 100 deposits and 100 withdrawals (S-22.1)
        point = points[step % 4]
        # Only the fsync_dir point lets the write land, and those steps
        # are every fourth - so the direction cycles in blocks of four to
        # keep the landed operations alternating and the balances
        # oscillating instead of draining.
        profile = Profile.load(path)  # a fresh process sees the disk
        operation = profile.deposit if (step % 8) < 4 else profile.withdraw
        with crash_at(point):
            try:
                operation(1, path)
            except InjectedCrash:
                pass
        # Restart: the record on disk is valid and the chips conserved.
        reloaded = Profile.load(path)
        assert reloaded.name == "Player"
        assert reloaded.bank + reloaded.wallet == total
        assert reloaded.bank >= 0 and reloaded.wallet >= 0
    # No temp litter survived the run.
    assert sorted(os.listdir(tmp_path)) == ["p.json"]