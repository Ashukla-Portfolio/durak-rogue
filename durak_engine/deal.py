"""Game setup: first-player draw, the deal, and trump (R-02, R-03; F-03).

Deck convention used everywhere in the engine: a list whose LAST element is
the top card (drawn next) and whose FIRST element is the bottom card.
"""

import random

from durak_engine.cards import Card, build_deck, shuffled

HAND_SIZE = 6


def draw_for_first_player(players: int, deck: list[Card], rng: random.Random):
    """Each player draws one card; the highest rank goes first (R-03).

    Ties: only the tied players draw again, from the cards still in `deck`.
    If too few cards remain for a round (possible only in long tie chains),
    the cards drawn in earlier rounds are shuffled back in before the round
    starts. Trump does not exist yet, so suits are ignored.

    Returns (first_seat, rounds) where rounds is a list of {seat: card} dicts,
    one per drawing round. `deck` is consumed; the caller rebuilds the deck.
    """
    deck = list(deck)
    drawn_earlier: list[Card] = []
    contenders = list(range(players))
    rounds = []
    while True:
        if len(deck) < len(contenders):                   # refill from earlier rounds
            deck, drawn_earlier = shuffled(deck + drawn_earlier, rng), []
        draws = {seat: deck.pop() for seat in contenders}
        drawn_earlier.extend(draws.values())
        rounds.append(draws)
        best = max(card.rank for card in draws.values())
        contenders = [seat for seat in contenders if draws[seat].rank == best]
        if len(contenders) == 1:
            return contenders[0], rounds


def deal(players: int, deck: list[Card], first: int) -> list[list[Card]]:
    """Deal one card at a time, starting with `first` and going clockwise,
    until every hand holds 6 (R-02). Cards are taken from the top of `deck`."""
    hands = [[] for _ in range(players)]
    for _ in range(HAND_SIZE):
        for offset in range(players):
            hands[(first + offset) % players].append(deck.pop())
    return hands


def flip_trump(deck: list[Card]) -> Card:
    """Turn the top card face up and move it to the bottom (R-02).
    It stays visible and is the last card drawn; its suit is trump."""
    card = deck.pop()
    deck.insert(0, card)
    return card


def prepare(players: int, rng: random.Random) -> dict:
    """Full setup in rule order: draw for first player, reshuffle the whole
    deck, deal, then flip trump (trump is decided only after the draw)."""
    full_deck = build_deck(players)
    first, rounds = draw_for_first_player(players, shuffled(full_deck, rng), rng)
    deck = shuffled(full_deck, rng)                 # every card back, reshuffled
    hands = deal(players, deck, first)
    trump_card = flip_trump(deck)
    return {"first": first, "draw_rounds": rounds, "hands": hands,
            "deck": deck, "trump_card": trump_card}
