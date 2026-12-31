"""The game table screen (F-12 to F-15 on this rebuild branch): what gets
drawn, click-then-target input, AI pacing, the hot-seat handoff, pause and
the game-over panel. Headless on SDL's dummy driver (tests/conftest.py).

The screen is driven the way App.step drives it - handle_event then update
then draw - so these tests are the play-through a test driver can reach;
how it looks and feels on a desktop is for docs/manual-test-checklist.md.
"""

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from durak_engine.actions import Lead, PassOffer
from durak_ui.cards_art import CardArt
from durak_ui.game_screen import GameScreen
from durak_ui.seats import AI, SeatConfig

pygame.font.init()
pygame.display.init()


class FakeApp:
    """The game screen needs app.screen, app.ai_delay and app.art."""

    def __init__(self, size=(1280, 720), ai_delay=0.0):
        self.screen = pygame.Surface(size)
        self.ai_delay = ai_delay
        self.art = CardArt()
        self.switched = None
        self.running = True

    def switch(self, scene) -> None:
        self.switched = scene


def make_screen(seats=None, seed=1, **kwargs):
    app = FakeApp()
    return GameScreen(app, seats or SeatConfig.one_human(3), seed, **kwargs), app


def click(screen, rect) -> None:
    """A real left click at the centre of a rectangle."""
    event = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1,
                               pos=(rect[0] + rect[2] // 2, rect[1] + rect[3] // 2))
    screen.handle_event(event)


def lead_screen(seats=None, seeds=range(60)):
    """A screen where the viewer (seat 0) opens the first attack."""
    for seed in seeds:
        screen, app = make_screen(seats=seats, seed=seed)
        if screen.game.state.phase == "lead" and screen.game.decision_seat() == 0:
            return screen, app
    raise AssertionError("no seed where seat 0 leads")


def drive(screen, stop, limit=20000):
    """Play the screen itself until `stop(screen)` or the match ends.

    The human seat answers with the first legal action, the AI seats go
    through update() on a stepped clock, so a whole match runs in a blink.
    """
    now = 0.0
    for _ in range(limit):
        if stop(screen) or screen.game.state.phase == "over":
            return stop(screen)
        if screen.handoff_to is not None:
            screen.accept_handoff()
        elif screen.human_to_act:
            screen.submit(screen.legal()[0])
        else:
            now += 0.05
            screen.update(now)
    raise AssertionError("the match did not finish within the limit")


# ------------------------------------------------------------------ drawing
def test_draw_logs_the_viewers_hand_the_deck_and_the_table():
    screen, app = make_screen(seed=4)
    screen.draw(app.screen)
    hand = screen.log.of("hand")
    assert len(hand) == len(screen.game.state.hands[0])
    assert {e.seat for e in hand} == {0}                 # only the viewer's cards
    assert screen.log.of("deck") and screen.log.of("trump")
    assert screen.log.of("cap") and screen.log.of("status")
    assert screen.log.of("opponent")                     # seat boxes, never their cards
    assert not [e for e in screen.log.faces() if e.kind == "opponent"]


def test_a_refused_click_changes_nothing():
    screen, app = make_screen(seed=5)
    before = screen.game.state_hash()
    screen.play_on_table()                               # nothing selected
    assert screen.message == "Pick a card first."
    assert screen.game.state_hash() == before
    assert screen.selected is None

# ------------------------------------------------------------------ input
def test_click_a_hand_card_then_the_table_leads():
    screen, app = lead_screen()
    card = next(a.card for a in screen.legal() if isinstance(a, Lead))
    layout = screen.layout(app.screen)
    hand = screen.sorted_hand()
    click(screen, layout.hand_rects(len(hand))[hand.index(card)])
    assert screen.selected == card
    click(screen, layout.table)
    assert screen.game.state.pairs[0].attack.card == card
    assert screen.game.state.phase == "offer"
    assert str(card) in screen.move_lines[-1]


def test_take_button_when_the_viewer_defends():
    screen, app = make_screen(seed=1)
    assert drive(screen, lambda s: s.game.state.phase == "defend" and s.game.state.defender == s.viewer)
    assert "take" in screen.buttons                      # offered only when it is legal
    seat = screen.viewer
    screen.press("take")
    assert screen.game.state.taken[seat] > 0
    assert screen.move_lines[-1].endswith("take the cards")


# ------------------------------------------------------------------ pacing
def test_ai_actions_are_paced():
    # No human seat: this isolates the scheduler (S-12.5) from human turns.
    screen, app = make_screen(seats=SeatConfig([AI] * 4), ai_delay=1.0)
    now = 0.0
    while len(screen.ai_action_times) < 20 and screen.game.state.phase != "over":
        now += 0.05
        screen.update(now)
    gaps = [b - a for a, b in zip(screen.ai_action_times, screen.ai_action_times[1:])]
    assert len(gaps) == 19
    assert all(0.99 <= gap <= 1.06 for gap in gaps)      # one action per 1.0 s


def test_pause_stops_the_ai_and_the_input():
    screen, app = make_screen(seed=6)
    screen.press("pause")
    assert screen.paused and set(screen.buttons) == {"resume", "options", "menu"}
    before = screen.game.state_hash()
    for step in range(10):
        screen.update(1000.0 + step)
    assert screen.game.state_hash() == before            # the AI waits
    assert not screen.human_to_act
    screen.draw(app.screen)
    assert "Paused" in screen.log.texts()
    screen.press("resume")
    assert not screen.paused and "pause" in screen.buttons


# ------------------------------------------------------------------ hot seat
def test_handoff_hides_the_hand_until_it_is_taken():
    screen, app = make_screen(seats=SeatConfig.all_human(2), seed=3)
    drive(screen, lambda s: s.handoff_to is not None, limit=200)
    assert screen.handoff_to is not None
    screen.draw(app.screen)
    assert screen.log.of("hand") == []                   # nobody's hand while handed over
    assert "Pass the device" in screen.log.texts()
    click(screen, (0, 0, 10, 10))                          # any click takes the device
    assert screen.handoff_to is None and screen.handoff_count == 1
    assert screen.viewer == screen.humans[1]
    screen.draw(app.screen)
    assert {e.seat for e in screen.log.of("hand")} == {screen.viewer}


# ------------------------------------------------------------------ the end
def test_a_whole_match_reaches_the_game_over_panel():
    outcomes = []
    screen, app = make_screen(seed=7, on_finish=outcomes.append)
    drive(screen, lambda s: s.game.state.phase == "over")
    assert screen.game.state.finished
    assert len(outcomes) == 1                            # reported once, not per frame
    assert outcomes[0].winner == screen.game.outcome.winner
    assert len(screen.move_lines) == len(screen.game.applied_actions)
    screen.draw(app.screen)
    assert "Match over" in screen.log.texts()
    assert set(screen.buttons) == {"menu"}
    assert screen.chips >= 0


def test_menu_leaves_the_table():
    went = []
    screen, app = make_screen(seed=8, on_quit=lambda: went.append(True))
    screen.press("pause")
    screen.press("menu")
    assert went == [True]


# ------------------------------------------------------------------ highlights
def test_nothing_glowsWithout_a_selection():
    screen, app = lead_screen()
    assert not screen.table_target()
    assert screen.pass_targets() == set()
    assert screen.defend_targets() == set()
    screen.draw(app.screen)
    assert screen.log.of("table_glow") == []


def test_highlights_follow_the_selected_card():
    screen, app = lead_screen()
    card = next(a.card for a in screen.legal() if isinstance(a, Lead))
    screen.toggle_select(card)
    assert screen.selected == card
    assert screen.table_target()                 # the table takes it (S-13.6)
    screen.draw(app.screen)
    assert screen.log.of("table_glow")
    marks = {e.card: e.mark for e in screen.log.of("hand")}
    assert marks[card.label] == "selected"
    assert "legal" in marks.values()               # the others still read as playable
    screen.toggle_select(card)                   # unselecting clears the glow
    assert screen.selected is None
    screen.draw(app.screen)
    assert screen.log.of("table_glow") == []


# ------------------------------------------------------------------ move list
def test_moves_drop_down_lists_the_match():
    screen, app = make_screen(seed=9)
    drive(screen, lambda s: len(s.move_lines) >= 6)
    screen.press("moves")
    assert screen.show_moves and "moves" in screen.buttons
    screen.draw(app.screen)
    assert "Moves - newest last" in screen.log.texts()
    moves = screen.log.of("move")
    assert 0 < len(moves) <= len(screen.move_lines)
    assert moves[-1].text.startswith(f"{len(screen.move_lines)}.")   # newest last
    screen.press("moves")
    screen.draw(app.screen)
    assert not screen.show_moves and screen.log.of("move") == []


def test_clicking_the_table_closes_the_move_list():
    screen, app = make_screen(seed=9)
    screen.press("moves")
    click(screen, screen.layout(app.screen).table)
    assert not screen.show_moves
    assert screen.game.state.pairs == []         # and it played nothing


# ---------------------------------------------------------------------- undo
def run_ai(screen, steps=60):
    """Let the AI answer, one action per 1.0 s of fake clock."""
    for step in range(steps):
        if screen.game.state.phase == "over":
            return
        screen.update(1000.0 + step)


def test_undo_is_offered_only_after_a_decision():
    screen, app = lead_screen()
    assert screen.undo_stack == []
    assert "undo" not in screen.buttons
    assert not screen.undo()                       # nothing to undo
    assert screen.message == "Nothing to undo."


def test_undo_returns_to_the_position_before_a_decision():
    screen, app = lead_screen()
    card = next(a.card for a in screen.legal() if isinstance(a, Lead))
    before = screen.game.state_hash()
    assert screen.submit(Lead(card))
    assert screen.game.state_hash() != before
    assert "undo" in screen.buttons
    assert screen.undo()
    assert screen.game.state_hash() == before      # exactly where it was
    assert screen.move_lines == []
    assert screen.selected is None
    assert screen.undo_stack == []
    assert "undo" not in screen.buttons


def test_undo_steps_back_one_decision_at_a_time():
    screen, app = lead_screen()
    first = next(a.card for a in screen.legal() if isinstance(a, Lead))
    screen.submit(Lead(first))
    assert len(screen.move_lines) == 1
    # In a three-seat game the opening offer comes back to the viewer, so the
    # second decision is the human's too.
    assert screen.submit(PassOffer())
    assert len(screen.move_lines) == 2 and len(screen.undo_stack) == 2
    screen.undo()
    assert len(screen.move_lines) == 1 and len(screen.undo_stack) == 1
    screen.undo()
    assert screen.move_lines == [] and not screen.undo_stack


def test_undo_then_the_same_moves_replay_the_same_reply():
    """S-14.4: the agents are restored with the game, so the AI answers the
    same way instead of dealing a different reply."""
    screen, app = lead_screen()
    card = next(a.card for a in screen.legal() if isinstance(a, Lead))
    screen.submit(Lead(card))
    screen.submit(PassOffer())              # hands the offer to an AI seat
    run_ai(screen)
    assert len(screen.move_lines) > 2       # the AI really did answer
    first = screen.game.state_hash()
    screen.undo()
    assert screen.game.state_hash() != first
    screen.submit(PassOffer())
    run_ai(screen)
    assert screen.game.state_hash() == first


# ------------------------------------------------- pile-on prompt and reveals
def test_pile_on_prompt_is_asked_once_and_answers_itself():
    """S-13.3 / T-13.3.1: an offer the player can answer is asked as a
    question, drawn once, and answering it closes the question."""
    screen, app = lead_screen()
    screen.submit(screen.legal()[0])          # lead; the offer comes round
    assert screen.game.state.phase == "offer"
    assert screen._prompt() is not None       # the offer is the player's
    screen.draw(app.screen)
    assert screen.prompt_count == 1
    assert any(e.kind == "overlay" for e in screen.log.of("overlay"))
    screen.submit(PassOffer())
    screen.draw(app.screen)
    assert screen.prompt_count == 1           # not counted again


def test_pile_on_prompt_is_not_shown_for_an_offer_the_player_cannot_answer():
    screen, app = lead_screen()
    drive(screen, lambda s: s.game.state.phase == "offer" and s._prompt() is not None)
    assert screen._prompt() is not None
    offer_seat = screen.game.state.offer_queue[screen.game.state.offer_pos]
    screen.humans = [s for s in screen.humans if s != offer_seat]
    assert screen._prompt() is None


def test_revealed_trump_is_shown_as_a_card_then_becomes_text():
    """S-12.7 / T-12.7.1: a card for REVEAL_SECONDS, then a text line."""
    screen, app = make_screen()
    st = screen.game.state
    card = next(iter(st.hands[1]))            # a real card, moved out of its hand
    st.hands[1].remove(card)
    st.revealed.append((card, 1))
    screen.update(1000.0)
    assert len(screen.revealed_seen) == 1
    screen.draw(app.screen)
    assert any(e.kind == "revealed_card" for e in screen.log.of("revealed_card"))
    screen.update(1000.0 + 3000.0)            # past REVEAL_SECONDS
    assert screen.revealed_seen == []
    screen.draw(app.screen)
    assert any(e.kind == "revealed" for e in screen.log.of("revealed"))   # still text


def test_a_transfer_slides_the_pairs_to_the_new_defenders_side():
    """T-12.6.2: the trigger is the defender changing, not a card moving - a
    transfer discards a card from the defender's hand, and the pairs jump to
    the new defender's side, so they slide instead of snapping."""
    from durak_engine.actions import Transfer
    for seed in range(30):
        screen, app = make_screen(seed=seed)
        drive(screen, lambda s: any(isinstance(a, Transfer) for a in s.legal()), limit=400)
        if not any(isinstance(a, Transfer) for a in screen.legal()):
            continue
        if not screen.game.state.pairs:
            continue
        action = next(a for a in screen.legal() if isinstance(a, Transfer))
        watch = screen.game.state.pairs[0].attack.card.label
        screen.submit(action)
        assert screen.slide_from is not None
        started = screen.slide_from[1]
        xs = []
        for step in range(12):
            screen.update(started + step * 0.05)
            screen.draw(app.screen)
            entry = next((e for e in screen.log.of("table_attack") if e.card == watch), None)
            assert entry is not None
            xs.append(entry.rect[0])
        assert len(set(xs)) > 2, f"the pair never moved: {xs}"
        assert len(set(xs[-4:])) == 1, "and it settles rather than drifting"
        return
    raise AssertionError("no seed produced a transfer with pairs on the table")


def test_a_click_during_a_slide_lands_on_the_card_as_drawn():
    """T-12.6.3: the click hit-test and the drawing go through the same
    rects, so clicking a pair mid-slide hits it where the player sees it
    rather than missing and hitting where it will settle."""
    from durak_engine.actions import Transfer
    for seed in range(30):
        screen, app = make_screen(seed=seed)
        drive(screen, lambda s: any(isinstance(a, Transfer) for a in s.legal()), limit=400)
        if not any(isinstance(a, Transfer) for a in screen.legal()):
            continue
        if not screen.game.state.pairs:
            continue
        screen.submit(next(a for a in screen.legal() if isinstance(a, Transfer)))
        started = screen.slide_from[1]
        screen.update(started + 0.1)               # mid-slide
        layout = screen.layout(app.screen)
        drawn = screen.pair_rects_on_table(layout)
        settled = layout.pair_rects(len(screen.game.state.pairs), screen.game.state.defender)
        if drawn[0][0] == settled[0][0]:
            continue                                # nothing to tell apart here
        # A click at the centre of the drawn card must reach that pair, and a
        # click at the centre of where it will settle must not.
        hits = []
        screen.defend_with = lambda i: hits.append(i)
        attack = drawn[0][0]
        screen.click((attack[0] + attack[2] // 2, attack[1] + attack[3] // 2))
        assert hits == [0], f"a click on the drawn card must reach pair 0, got {hits}"
        hits.clear()
        target = settled[0][0]
        screen.click((target[0] + target[2] // 2, target[1] + target[3] // 2))
        assert hits != [0] or target == attack, \
            "the settled spot must not silently hit the moving card"
        return
    raise AssertionError("no seed produced a transfer with pairs on the table")


def test_undoing_past_the_end_does_not_report_the_match_twice():
    """on_finish is the run layer's hook for awarding chips (E-05), so one
    match must report one outcome even if the player undoes past the end and
    plays on. Not reachable through the UI - Undo is not offered once the
    match is over - but the hook must not be able to trip over it."""
    outcomes = []
    screen, app = make_screen(seed=7, on_finish=outcomes.append)
    drive(screen, lambda s: s.game.state.phase == "over")
    assert len(outcomes) == 1
    assert set(screen.buttons) == {"menu"}        # Undo is not offered after the end
    screen.undo()
    assert screen.game.state.phase != "over"
    drive(screen, lambda s: s.game.state.phase == "over")
    assert len(outcomes) == 1, "one match reported twice"
