"""The turn machine: validate an action, then apply it (F-04 to F-07).

Turn flow (R-05 to R-16 plus the clarified rules in the project decisions):

  OPEN    the attacker plays one or more cards of one rank
  OFFER   eligible seats, clockwise from the lead attacker (defender skipped),
          may each add cards or pass; the round closes once every eligible
          seat has passed since the last card was added
  DEFEND  the defender beats one attack, transfers, reveals or takes
          - after each defence card a new offer round opens
          - reaching the cap, or a closed round with everything beaten,
            is a SUCCESS; taking is a FAILURE (ends the turn at once)
  then    cards are returned / discarded / taken, everyone draws, and the
          game either ends (durak) or the next turn begins
"""

from collections import Counter

from durak_engine import actions as A
from durak_engine.cards import beats
from durak_engine.deal import HAND_SIZE
from durak_engine.state import (DEFEND, OFFER, OPEN, OVER, GameState, Pair, begin_turn,
                                defence_cap, eligible_seats, next_active, next_attacker,
                                ranks_in_play, undefended)


# ============================================================================
# Validation: returns None if the action is legal, otherwise a reason code.
# Validation never changes the state.
# ============================================================================

def validate(state: GameState, action) -> str | None:
    if state.phase == OVER:
        return A.GAME_OVER
    if isinstance(action, A.Attack):
        return _check_attack(state, action)
    if isinstance(action, A.Pass):
        return None if state.phase == OFFER and action.seat == state.to_act else A.NOT_YOUR_TURN
    # Everything else is a defender move, allowed only when the defender is to act.
    if action.seat != state.defender or state.phase != DEFEND:
        return A.NOT_YOUR_TURN
    if isinstance(action, A.Defend):
        return _check_defend(state, action)
    if isinstance(action, A.Take):
        return None
    if isinstance(action, A.Transfer):
        return _check_transfer(state, action.seat, action.cards)
    if isinstance(action, A.Reveal):
        if action.card.suit != state.trump:
            return A.NOT_TRUMP
        return _check_transfer(state, action.seat, (action.card,))
    raise TypeError(f"unknown action {action!r}")


def _holds(hand, cards) -> bool:
    """True if every card is in the hand (and no card is listed twice)."""
    return len(set(cards)) == len(cards) and not (Counter(cards) - Counter(hand))


def _check_attack(state: GameState, action: A.Attack) -> str | None:
    seat = action.seat
    if state.phase == OPEN:
        if seat != state.attacker:
            return A.NOT_YOUR_TURN
    else:
        # Adding cards: the defender and seats out of reach are never eligible.
        if seat == state.defender or seat not in eligible_seats(state):
            return A.NOT_ELIGIBLE
        if state.phase != OFFER or seat != state.to_act:
            return A.NOT_YOUR_TURN
    if not action.cards:
        return A.EMPTY_ACTION
    if not _holds(state.hands[seat], action.cards):
        return A.CARD_NOT_IN_HAND
    if state.phase == OPEN:
        if len({c.rank for c in action.cards}) > 1:
            return A.MIXED_RANKS
    elif any(c.rank not in ranks_in_play(state) for c in action.cards):
        return A.RANK_NOT_IN_PLAY
    return None


def _check_defend(state: GameState, action: A.Defend) -> str | None:
    if action.card not in state.hands[action.seat]:
        return A.CARD_NOT_IN_HAND
    if not 0 <= action.target < len(state.table):
        return A.NO_SUCH_ATTACK
    pair = state.table[action.target]
    if pair.defence is not None:
        return A.ALREADY_DEFENDED
    if not beats(action.card, pair.attack, state.trump):
        return A.DOES_NOT_BEAT
    return None


def _check_transfer(state: GameState, seat: int, cards) -> str | None:
    """Shared by Transfer (cards played) and Reveal (one trump shown)."""
    if state.defences > 0:
        return A.DEFENCE_STARTED
    if not cards:
        return A.EMPTY_ACTION
    if not _holds(state.hands[seat], cards):
        return A.CARD_NOT_IN_HAND
    rank = state.table[0].attack.rank          # before any defence all attacks share one rank
    if any(c.rank != rank for c in cards):
        return A.RANK_NOT_IN_PLAY
    if next_active(state, seat) is None:
        return A.NO_NEXT_DEFENDER
    return None


# ============================================================================
# Applying actions
# ============================================================================

def play(state: GameState, action) -> None:
    """Validate and apply one action; raises IllegalAction if it is rejected."""
    reason = validate(state, action)
    if reason:
        raise A.IllegalAction(reason, action)
    if isinstance(action, A.Attack):
        _put_attacks(state, action.seat, action.cards)
        if state.phase == OPEN:
            _start_offer_round(state)               # R-16: offers after the opening attack
        else:
            state.passed.clear()                    # a card was added: everyone may respond again
            _offer_next(state, after=action.seat)
    elif isinstance(action, A.Pass):
        state.passed.add(action.seat)
        _offer_next(state, after=action.seat)
    elif isinstance(action, A.Defend):
        _defend(state, action)
    elif isinstance(action, A.Take):
        _resolve(state, success=False)
    elif isinstance(action, A.Transfer):
        _put_attacks(state, action.seat, action.cards)
        _pass_attack_on(state, action.seat)
    elif isinstance(action, A.Reveal):
        state.revealed.append((action.seat, action.card))   # visible to all until turn end
        _pass_attack_on(state, action.seat)


def _put_attacks(state: GameState, seat: int, cards) -> None:
    """Move cards from a hand to the table, remembering who played each (R-12, R-13)."""
    for card in cards:
        state.hands[seat].remove(card)
        state.table.append(Pair(card, seat, state.seq))
        state.seq += 1
    if seat not in state.submit_order:
        state.submit_order.append(seat)


# --- offer rounds (R-16, S-05.6) ---------------------------------------------------------

def _start_offer_round(state: GameState) -> None:
    """Open a round of offers starting with the lead attacker."""
    state.phase = OFFER
    state.passed = set()
    _offer_next(state, after=state.attacker - 1)       # "after attacker-1" = the attacker first


def _offer_next(state: GameState, after: int) -> None:
    """Offer to the next eligible seat clockwise that has not passed, or close the round."""
    eligible = eligible_seats(state)
    waiting = [s for s in eligible if s not in state.passed]
    if not waiting:
        _close_offer_round(state)
        return
    for step in range(1, state.players + 1):
        seat = (after + step) % state.players
        if seat in waiting:
            state.to_act = seat
            return


def _close_offer_round(state: GameState) -> None:
    """Everyone passed: success if every attack is beaten, otherwise the defender moves."""
    if not undefended(state):
        _resolve(state, success=True)
    else:
        state.phase, state.to_act = DEFEND, state.defender


# --- defender moves -------------------------------------------------------------------

def _defend(state: GameState, action: A.Defend) -> None:
    state.hands[action.seat].remove(action.card)
    state.table[action.target].defence = action.card
    state.defences += 1
    if state.defences >= state.cap:
        _resolve(state, success=True)                 # R-07: reaching the cap is a success
    else:
        _start_offer_round(state)                     # R-16: offers after every defence card


def _pass_attack_on(state: GameState, seat: int) -> None:
    """Transfer / reveal: every card in play now attacks the next seat clockwise (R-10)."""
    new_defender = next_active(state, seat)
    state.attacker = seat                             # the transferrer leads the offers
    state.defender = new_defender
    state.cap = defence_cap(len(state.hands[new_defender]))   # S-07.4
    _start_offer_round(state)


# --- end of turn (R-09, R-12, R-13, R-14) ----------------------------------------------------

def _resolve(state: GameState, success: bool) -> None:
    defender = state.defender
    returned = []
    if success:
        for pair in state.table:
            if pair.defence:                          # beaten pairs leave the game
                state.discard += [pair.attack, pair.defence]
            else:                                     # undefended cards go back to their owner
                state.hands[pair.by].append(pair.attack)
                returned.append([pair.by, str(pair.attack)])
    else:
        for pair in state.table:                      # the defender takes everything
            state.hands[defender].append(pair.attack)
            if pair.defence:
                state.hands[defender].append(pair.defence)
    state.table = []
    state.last_result = {"success": success, "defender": defender, "returned": returned}
    _draw_phase(state)

    holders = [s for s in range(state.players) if state.hands[s]]
    if len(holders) <= 1:                             # R-14: game over
        state.durak = holders[0] if holders else defender
        state.phase, state.to_act = OVER, None
        return
    begin_turn(state, next_attacker(state, success))


def draw_queue(state: GameState) -> list[int]:
    """R-13: attackers in the order they first played a card, then the defender last."""
    return [s for s in state.submit_order if s != state.defender] + [state.defender]


def _draw_phase(state: GameState) -> None:
    for seat in draw_queue(state):
        hand = state.hands[seat]
        while len(hand) < HAND_SIZE and state.deck:
            hand.append(state.deck.pop())             # the face-up trump is drawn last
