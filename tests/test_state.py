"""F-04 state and roles: S-04.1, S-04.2, S-04.3, S-04.6 and seat distance for S-05.4."""

from durak_engine.state import (conservation_problems, defence_cap, eligible_seats, from_dict,
                                new_game, next_active, next_attacker, seat_distance, state_hash,
                                to_dict)
from tests.engine_adapter import state_from_spec

N_RANGE = range(2, 9)


def spec(players, empty=(), defender=None, attacker=0):
    """Every seat holds one card except those listed in `empty`."""
    hands = [[] if s in empty else [f"{2 + s}S"] for s in range(players)]
    data = {"players": players, "trump": "H", "hands": hands, "attacker": attacker}
    if defender is not None:
        data["defender"] = defender
    return state_from_spec(data)


# --- S-04.1 / T-04.1.1 state types, serialised without loss --------------------------

def test_state_for_every_player_count_round_trips_through_serialisation():
    for n in N_RANGE:
        state = new_game(n, seed=n)
        copy = from_dict(to_dict(state))
        assert to_dict(copy) == to_dict(state)
        assert state_hash(copy) == state_hash(state)


# --- S-04.1 / T-04.1.2 conservation invariant -------------------------------------

def test_fresh_games_conserve_every_card():
    for n in N_RANGE:
        assert conservation_problems(new_game(n, seed=1)) == []


def test_a_removed_card_is_flagged():
    state = new_game(4, seed=1)
    removed = state.hands[0].pop()
    assert conservation_problems(state) == [f"missing {removed}"]


def test_a_duplicated_card_is_flagged():
    state = new_game(4, seed=1)
    state.discard.append(state.hands[0][0])
    assert conservation_problems(state) == [f"extra {state.hands[0][0]}"]


# --- S-04.2 / T-04.2.1 roles and clockwise order ------------------------------------

def test_defender_is_next_seat_clockwise_for_every_player_count():
    for n in N_RANGE:
        for attacker in range(n):
            state = spec(n, attacker=attacker)
            assert state.defender == (attacker + 1) % n


def test_role_transitions_after_success_and_failure():
    for n in N_RANGE:
        state = spec(n, attacker=0)                     # defender is seat 1
        assert next_attacker(state, success=True) == 1  # old defender attacks next
        expected_after_failure = 0 if n == 2 else 2     # N=2: back to the original attacker
        assert next_attacker(state, success=False) == expected_after_failure


# --- S-04.3 / T-04.3.1 cap ---------------------------------------------------------

def test_cap_is_min_of_six_and_hand_size():
    assert [defence_cap(h) for h in (9, 6, 4, 1)] == [6, 6, 4, 1]


# --- S-04.6 / T-04.6.1, T-04.6.2 empty-handed players are out of rotation ------------

def test_empty_seat_is_skipped_for_defender_and_next_attacker():
    state = spec(4, empty=(2,), attacker=1)
    assert state.defender == 3                          # seat 2 is skipped
    assert next_attacker(state, success=True) == 3      # after a success seat 3 attacks
    assert next_active(state, 3) == 0


def test_seat_distance_ignores_emptied_seats_at_eight_players():
    full = spec(8, defender=0, attacker=7)
    assert [seat_distance(full, s, 0) for s in range(8)] == [0, 1, 2, 3, 4, 3, 2, 1]
    emptied = spec(8, empty=(1, 7), defender=0, attacker=6)
    # Seats 1 and 7 are ignored, so seat 2 is now 1 away and seat 6 is 1 away.
    assert {s: seat_distance(emptied, s, 0) for s in (2, 3, 4, 5, 6)} == {2: 1, 3: 2, 4: 3, 5: 2, 6: 1}


# --- S-05.4 / T-05.4.1, T-05.4.2 pile-on eligibility by player count --------------------

def test_seat_distances_from_the_defender_for_6_7_8():
    expected = {6: [0, 1, 2, 3, 2, 1], 7: [0, 1, 2, 3, 3, 2, 1], 8: [0, 1, 2, 3, 4, 3, 2, 1]}
    for n, distances in expected.items():
        state = spec(n, defender=0, attacker=n - 1)
        assert [seat_distance(state, s, 0) for s in range(n)] == distances


def test_eligible_counts_for_every_player_count():
    rejected = {2: 0, 3: 0, 4: 0, 5: 0, 6: 1, 7: 2, 8: 3}
    for n in N_RANGE:
        state = spec(n)                                  # attacker 0, defender 1
        eligible = eligible_seats(state)
        assert 1 not in eligible                         # never the defender
        assert len(eligible) == min(4, n - 1)
        assert (n - 1) - len(eligible) == rejected[n]


def test_eligibility_is_measured_over_players_still_holding_cards():
    # 8 seats, two emptied: 6 active players -> exactly 1 non-defender is excluded.
    state = spec(8, empty=(4, 5), defender=0, attacker=7)
    assert sorted(eligible_seats(state)) == [1, 2, 6, 7]  # seat 3 is 3 away (excluded)
