"""Item behaviour tests (E-06, F-35, S-35.1, T-35.1.2).

Every item is tested held by the player (seat 0) and by an opponent
(seat 1), per the ticket: the mechanics are the same, the holder just
changes. Mechanics that need a live position (takes, turn ends, the deck
running out) fire the engine's hooks directly on a real game - the
handlers only ever see the hook kwargs - and the soak at the end plays
real seeded games with items on both seats, checking conservation,
knowledge consistency and replays.
"""

from __future__ import annotations

import pytest

from durak_engine.game import Game
from durak_engine.hooks import HookBus
from durak_engine.knowledge import lowest_card
from durak_meta.items import CATALOG, register_items


def make_game(seed=0, holdings=None, n=2):
    bus = HookBus()
    if holdings:
        register_items(bus, holdings)
    return Game(seed, n, bus)


def known_of(game, seat, owner=None):
    kn = game.state.knowledge[seat]
    if owner is None:
        return set(kn)
    return {c for c, o in kn.items() if o == owner}


def low_key(state):
    return lambda c: (c.is_trump(state.trump_suit), c.plain_sort_key)


def test_catalog_shape():
    # T-35.1.1: the 20 items in the catalogue, five per rarity, with the
    # design doc's values (Deny chips) and strength points.
    assert len(CATALOG) == 20
    by_rarity: dict[str, list] = {}
    for item in CATALOG.values():
        by_rarity.setdefault(item.rarity, []).append(item.id)
        assert item.value == {"Common": 2, "Uncommon": 3, "Rare": 5,
                              "Legendary": 8}[item.rarity]
        assert item.points == {"Common": 1, "Uncommon": 2, "Rare": 3,
                               "Legendary": 4}[item.rarity]
        assert item.mechanics and set(item.mechanics) <= {"see", "swap", "give", "draw"}
    assert {r: len(ids) for r, ids in by_rarity.items()} == {
        "Common": 5, "Uncommon": 5, "Rare": 5, "Legendary": 5,
    }


def test_register_items_rejects_unknown_ids():
    bus = HookBus()
    with pytest.raises(ValueError):
        register_items(bus, {0: ["not_an_item"]})


# -- see items: knowledge at match start ------------------------------------

@pytest.mark.parametrize("holder", [0, 1])
def test_peek(holder):
    other = 1 - holder
    game = make_game(0, {holder: ["peek"]})
    shown = known_of(game, holder, other)
    assert len(shown) == 1
    assert shown <= set(game.state.hands[other])


@pytest.mark.parametrize("holder", [0, 1])
def test_open_book(holder):
    other = 1 - holder
    game = make_game(0, {holder: ["open_book"]})
    assert known_of(game, holder, other) == set(game.state.hands[other])
    assert len(known_of(game, holder, other)) == 6


@pytest.mark.parametrize("holder", [0, 1])
def test_snoop(holder):
    other = 1 - holder
    game = make_game(0, {holder: ["snoop"]})
    st = game.state
    top2 = set(sorted(st.hands[other], key=low_key(st), reverse=True)[:2])
    assert known_of(game, holder, other) == top2


@pytest.mark.parametrize("holder", [0, 1])
def test_trump_sniffer(holder):
    other = 1 - holder
    game = make_game(0, {holder: ["trump_sniffer"]})
    st = game.state
    trumps = {c for c in st.hands[other] if c.is_trump(st.trump_suit)}
    assert known_of(game, holder, other) == trumps
    # A trump drawn later is seen too.
    drawn = next(c for c in st.deck if c.is_trump(st.trump_suit))
    st.deck.remove(drawn)
    st.hands[other].append(drawn)
    game.bus.fire("draw", game._ctx, seat=other, card=drawn)
    assert drawn in known_of(game, holder, other)


@pytest.mark.parametrize("holder", [0, 1])
def test_trump_tell(holder):
    other = 1 - holder
    game = make_game(0, {holder: ["trump_tell"]})
    st = game.state
    # A non-trump draw is not seen.
    plain = next(c for c in st.deck if not c.is_trump(st.trump_suit))
    st.deck.remove(plain)
    st.hands[other].append(plain)
    game.bus.fire("draw", game._ctx, seat=other, card=plain)
    assert plain not in st.knowledge[holder]
    # A trump draw is seen.
    trump = next(c for c in st.deck if c.is_trump(st.trump_suit))
    st.deck.remove(trump)
    st.hands[other].append(trump)
    game.bus.fire("draw", game._ctx, seat=other, card=trump)
    assert trump in st.knowledge[holder]


@pytest.mark.parametrize("holder", [0, 1])
def test_card_counter(holder):
    other = 1 - holder
    game = make_game(0, {holder: ["card_counter"]})
    st = game.state
    # Two cards land in the opponent's hand (as after a take)...
    cards = []
    for _ in range(2):
        c = st.deck.pop()
        st.hands[other].append(c)
        cards.append(c)
    game.bus.fire("take", game._ctx, taker=other, lead_attacker=holder, cards=cards)
    assert set(cards) <= known_of(game, holder, other)


@pytest.mark.parametrize("holder", [0, 1])
def test_xray_specs(holder):
    other = 1 - holder
    game = make_game(0, {holder: ["xray_specs"]})
    st = game.state
    # Turn 1 fired at construction: the holder faces the defender unless
    # they are the defender, then the lead attacker (section 8).
    if st.defender == holder:
        expected = set(st.hands[st.attacker])
    else:
        expected = set(st.hands[st.defender])
    assert known_of(game, holder) == expected


# -- swap items ---------------------------------------------------------------

@pytest.mark.parametrize("holder", [0, 1])
def test_trade_winds(holder):
    other = 1 - holder
    game = make_game(0, {holder: ["trade_winds"]})
    st = game.state
    swaps = [e for e in game.events if e["type"] == "swap"]
    assert len(swaps) == 1
    ev = swaps[0]
    assert ev["seat_a"] == holder
    # The holder's lowest card went out; a random card of the left
    # player came in. Rebuild the pre-swap hand and check the lowest.
    out = next(c for c in st.hands[other] if str(c) == ev["card_a"])
    inn = next(c for c in st.hands[holder] if str(c) == ev["card_b"])
    pre_hand = (set(st.hands[holder]) - {inn}) | {out}
    assert out == min(pre_hand, key=low_key(st))


@pytest.mark.parametrize("holder", [0, 1])
def test_switch_hitter(holder):
    other = 1 - holder
    game = make_game(0, {holder: ["switch_hitter"]})
    st = game.state
    # Fire a turn start where the holder defends: the lowest card goes
    # out for a random card of the lead attacker.
    before_holder = set(st.hands[holder])
    before_other = set(st.hands[other])
    low = lowest_card(st, holder)
    game.bus.fire("turn_start", game._ctx, turn_number=99,
                  attacker=other, defender=holder)
    swaps = [e for e in game.events if e["type"] == "swap"]
    assert swaps
    ev = swaps[-1]
    assert ev["seat_a"] == holder and ev["card_a"] == str(low)
    assert low in set(st.hands[other])
    inn = next(c for c in st.hands[holder] if str(c) == ev["card_b"])
    assert inn in before_other
    assert set(st.hands[holder]) == (before_holder - {low}) | {inn}
    # A turn start where the holder does not defend: no swap.
    n_swaps = len(swaps)
    game.bus.fire("turn_start", game._ctx, turn_number=100,
                  attacker=holder, defender=other)
    assert len([e for e in game.events if e["type"] == "swap"]) == n_swaps


@pytest.mark.parametrize("holder", [0, 1])
def test_bait_and_switch(holder):
    other = 1 - holder
    game = make_game(0, {holder: ["bait_and_switch"]})
    st = game.state
    # The holder takes: two cards land in their hand; one of them swaps
    # for a random card of the player who led the attack.
    taken = []
    for _ in range(2):
        c = st.deck.pop()
        st.hands[holder].append(c)
        taken.append(c)
    before_other = set(st.hands[other])
    game.bus.fire("take", game._ctx, taker=holder, lead_attacker=other,
                  cards=taken)
    swaps = [e for e in game.events if e["type"] == "swap"]
    assert len(swaps) == 1
    ev = swaps[0]
    assert ev["seat_a"] == holder
    assert ev["card_a"] in {str(c) for c in taken}
    swapped_out = next(c for c in taken if str(c) == ev["card_a"])
    assert swapped_out in set(st.hands[other])
    inn = next(c for c in st.hands[holder] if str(c) == ev["card_b"])
    assert inn in before_other
    # Someone else taking: the holder's item does not fire.
    game2 = make_game(0, {holder: ["bait_and_switch"]})
    game2.bus.fire("take", game2._ctx, taker=1 - holder,
                   lead_attacker=holder, cards=[])
    assert not [e for e in game2.events if e["type"] == "swap"]


@pytest.mark.parametrize("holder", [0, 1])
def test_hand_me_down(holder):
    other = 1 - holder
    game = make_game(0, {holder: ["hand_me_down"]})
    st = game.state
    low = lowest_card(st, holder)
    before = set(st.hands[holder])
    table = []
    for _ in range(2):
        c = st.deck.pop()
        st.hands[other].append(c)
        table.append(c)
    # The defender takes an attack the holder led: the holder's lowest
    # card goes into their hand with it.
    game.bus.fire("take", game._ctx, taker=other, lead_attacker=holder,
                  cards=table)
    gives = [e for e in game.events if e["type"] == "give"]
    assert len(gives) == 1
    assert gives[0]["frm"] == holder and gives[0]["to"] == other
    assert gives[0]["card"] == str(low)
    assert low not in st.hands[holder] and low in st.hands[other]
    assert set(st.hands[holder]) == before - {low}


@pytest.mark.parametrize("holder", [0, 1])
def test_puppeteer(holder):
    other = 1 - holder
    game = make_game(0, {holder: ["puppeteer"]})
    st = game.state
    # Turn 1 fired at construction: the holder sees the left player's
    # (the opponent's) hand and their lowest card swapped for a random
    # card of theirs.
    swaps = [e for e in game.events if e["type"] == "swap"]
    assert len(swaps) == 1
    ev = swaps[0]
    assert ev["seat_a"] == holder
    out = next(c for c in st.hands[other] if str(c) == ev["card_a"])
    inn = next(c for c in st.hands[holder] if str(c) == ev["card_b"])
    pre_hand = (set(st.hands[holder]) - {inn}) | {out}
    assert out == min(pre_hand, key=low_key(st))
    # The shown hand is the opponent's hand as it was before the swap;
    # sync_knowledge then re-points the card that came to the holder at
    # its new owner (the holder itself).
    old_other = (set(st.hands[other]) - {out}) | {inn}
    assert known_of(game, holder, other) == old_other - {inn}
    assert st.knowledge[holder][inn] == holder


@pytest.mark.parametrize("holder", [0, 1])
def test_last_trade(holder):
    other = 1 - holder
    game = make_game(0, {holder: ["last_trade"]})
    st = game.state
    st.deck = []  # the deck is gone
    low = lowest_card(st, holder)
    game.bus.fire("turn_end", game._ctx, success=False,
                  lead_attacker=other, defender=holder, deck_empty=True)
    swaps = [e for e in game.events if e["type"] == "swap"]
    assert len(swaps) == 1
    ev = swaps[-1]
    assert ev["seat_a"] == holder and ev["card_a"] == str(low)
    assert low in set(st.hands[other])
    # With the deck not empty: no swap.
    game2 = make_game(0, {holder: ["last_trade"]})
    game2.bus.fire("turn_end", game2._ctx, success=False,
                   lead_attacker=1 - holder, defender=holder, deck_empty=False)
    assert not [e for e in game2.events if e["type"] == "swap"]


@pytest.mark.parametrize("holder", [0, 1])
def test_grand_larceny(holder):
    other = 1 - holder
    game = make_game(0, {holder: ["grand_larceny"]})
    st = game.state
    # The opponent holds fewer cards than the holder: the hands swap.
    c = st.hands[other].pop()
    st.hands[holder].append(c)
    other_hand = set(st.hands[other])  # 5 cards
    holder_hand = set(st.hands[holder])  # 7 cards
    game.bus.fire("deck_empty", game._ctx)
    assert set(st.hands[holder]) == other_hand
    assert set(st.hands[other]) == holder_hand
    # The holder holds fewer: nothing happens.
    game2 = make_game(0, {holder: ["grand_larceny"]})
    st2 = game2.state
    c2 = st2.hands[holder].pop()
    st2.hands[other].append(c2)  # holder 5, opponent 7: the holder holds fewer
    before = set(st2.hands[holder])
    game2.bus.fire("deck_empty", game2._ctx)
    assert set(st2.hands[holder]) == before
    assert c2 in set(st2.hands[other])


# -- draw items ---------------------------------------------------------------

@pytest.mark.parametrize("holder", [0, 1])
def test_heavy_pockets(holder):
    other = 1 - holder
    game = make_game(0, {holder: ["heavy_pockets"]})
    # The player on the holder's left refills to 7; everyone else to 6.
    assert game.refill_target(other) == 7
    assert game.refill_target(holder) == 6


@pytest.mark.parametrize("holder", [0, 1])
def test_avalanche(holder):
    other = 1 - holder
    game = make_game(0, {holder: ["avalanche"]})
    # Every opponent refills to 7.
    assert game.refill_target(other) == 7
    assert game.refill_target(holder) == 6


@pytest.mark.parametrize("holder", [0, 1])
def test_poisoned_well(holder):
    other = 1 - holder
    game = make_game(0, {holder: ["poisoned_well"]})
    # Every opponent refills to 8.
    assert game.refill_target(other) == 8
    assert game.refill_target(holder) == 6


@pytest.mark.parametrize("holder", [0, 1])
def test_overflow(holder):
    other = 1 - holder
    game = make_game(0, {holder: ["overflow"]})
    st = game.state
    before = len(st.hands[other])
    # A success on an attack the holder led: the defender draws 1 extra.
    game.bus.fire("turn_end", game._ctx, success=True, lead_attacker=holder,
                  defender=other, deck_empty=False)
    assert len(st.hands[other]) == before + 1
    # A success the holder didn't lead: no extra.
    game2 = make_game(0, {holder: ["overflow"]})
    st2 = game2.state
    before2 = len(st2.hands[other])
    game2.bus.fire("turn_end", game2._ctx, success=True, lead_attacker=other,
                   defender=holder, deck_empty=False)
    assert len(st2.hands[other]) == before2


@pytest.mark.parametrize("holder", [0, 1])
def test_undertow(holder):
    other = 1 - holder
    game = make_game(0, {holder: ["undertow"]})
    st = game.state
    table = []
    for _ in range(2):
        c = st.deck.pop()
        st.hands[other].append(c)
        table.append(c)
    before = len(st.hands[other])  # after the table cards landed
    # The defender takes an attack the holder led: they draw 2 at once.
    game.bus.fire("take", game._ctx, taker=other, lead_attacker=holder,
                  cards=table)
    assert len(st.hands[other]) == before + 2
    # An attack the holder didn't lead: no extra draws.
    game2 = make_game(0, {holder: ["undertow"]})
    st2 = game2.state
    before2 = len(st2.hands[other])
    game2.bus.fire("take", game2._ctx, taker=other, lead_attacker=1 - holder,
                   cards=[])
    assert len(st2.hands[other]) == before2


@pytest.mark.parametrize("holder", [0, 1])
def test_croupier(holder):
    other = 1 - holder
    game = make_game(0, {holder: ["croupier"]})
    st = game.state
    # Sees every card an opponent draws from the deck.
    c = st.deck.pop()
    st.hands[other].append(c)
    game.bus.fire("draw", game._ctx, seat=other, card=c)
    assert c in known_of(game, holder, other)
    # The holder's own draws are not shown to themselves.
    c2 = st.deck.pop()
    st.hands[holder].append(c2)
    game.bus.fire("draw", game._ctx, seat=holder, card=c2)
    assert c2 not in st.knowledge[holder]
    # An opponent beating a card the holder played draws 1 extra - at
    # the end of the turn, after the refill (section 8).
    before = len(st.hands[other])
    atk = next(iter(st.hands[holder]))
    game.bus.fire("card_beaten", game._ctx, seat=other,
                  card=next(iter(st.hands[other])), attack_card=atk,
                  attack_seat=holder)
    assert len(st.hands[other]) == before  # not yet
    game.bus.fire("turn_end", game._ctx, success=True, lead_attacker=holder,
                  defender=other, deck_empty=False)
    assert len(st.hands[other]) == before + 1


# -- soak: real seeded games with items on both seats --------------------------

def test_items_soak():
    """Seeded games with items on both seats (S-18.5, F-35): the engine's
    per-apply invariants hold (conservation is checked at every apply),
    knowledge never points at a card outside its owner's hand, games
    finish or stalemate cleanly, and replays are identical (the seeded
    stream makes item random choices replay-exact)."""
    from durak_ai.agents import RandomAgent
    from durak_ai.match import AIController, Match, StalemateError

    ids = sorted(CATALOG)
    finished = stalemates = 0
    for g in range(12):
        if g == 11:
            holdings = {0: list(ids)}  # extreme: all 20 items on one seat
        else:
            holdings = {0: ids[g::4], 1: ids[(g + 2)::4]}  # 5 each, rotating
        seed = 5000 + g

        def run_one():
            bus = HookBus()
            register_items(bus, holdings)
            controllers = [
                AIController(RandomAgent(seed * 10 + s + 1)) for s in range(2)
            ]
            return Match(seed, 2, controllers, bus=bus).run()

        try:
            game1 = run_one()
        except StalemateError:
            stalemates += 1
            with pytest.raises(StalemateError):  # deterministic stalemate
                run_one()
            continue
        finished += 1
        game2 = run_one()
        assert game1.state_hash() == game2.state_hash()
        assert game1.applied_actions == game2.applied_actions
        for knower in range(2):
            for card, owner in game1.state.knowledge[knower].items():
                assert card in game1.state.hands[owner]
    assert finished + stalemates == 12