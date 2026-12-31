"""The game table screen: rendering, human input, AI pacing, hot-seat
handoff, pause and game over (F-12, F-13, F-14, F-15).

Written against this branch's flat-action engine: Game(seed, n_players),
decision_seat() / legal_actions() / view_for() / apply(), the string
phases "lead" / "offer" / "defend" / "over", and Game.outcome at the end.
The screen drives the Game directly - every action a human submits is
checked against the engine's legal list first (the check HumanController.act
makes); Match's run loop drives whole matches, not frames, so the UI does
not use it.

Human input is "click cards, then click the target":
  - click hand cards to select / unselect them (only playable cards respond)
  - click the table to lead or pile on the selected card
  - click an unbeaten attack card to defend it with the selected card
  - click another seat's box to pass the attack on with the selected card
  - buttons: Take, Pass (decline an offer), Reveal (toggles reveal mode:
    the next seat click shows the selected trump to that seat), Undo (back
    one human decision), Pause, Moves (the move list), Options
Every refused action only shows its reason and changes nothing.
"""

from __future__ import annotations

import copy

import pygame

from durak_ai.agents import HeuristicAgent
from durak_engine.actions import (
    Add,
    Defend,
    Lead,
    PassOffer,
    RevealTransfer,
    Take,
    Transfer,
    TrumpTransfer,
)
from durak_engine.cards import Card
from durak_engine.game import Game
from durak_engine.views import view_for
from durak_meta.economy import chips_from_cards
from durak_ui import config
from durak_ui.cards_art import CARD_RATIO, CardArt, draw_suit
from durak_ui.drawlog import DrawLog
from durak_ui.esc_menu import EscMenu
from durak_ui.layout import Layout
from durak_ui.seats import SeatConfig
from durak_ui.widgets import Button, describe_action, draw_text

_OUTLINE = {"legal": config.HIGHLIGHT, "selected": config.SELECTED, "target": config.RETURNED}
_PHASE_TEXT = {
    "lead": "to lead",
    "offer": "to pile on or pass",
    "defend": "to defend or take",
    "over": "match over",
}
_BUTTON_LABEL = {"take": "Take", "pass": "Pass", "reveal": "Reveal",
                 "pause": "Pause", "resume": "Resume", "menu": "Menu", "moves": "Moves",
                 "options": "Options", "undo": "Undo"}


def contains(rect, pos) -> bool:
    x, y, w, h = rect
    return x <= pos[0] < x + w and y <= pos[1] < y + h


class GameScreen:
    def __init__(self, app, seats: SeatConfig, seed: int, ai_delay: float | None = None,
                 on_finish=None, agent_factory=None, info: str = "", on_quit=None):
        self.app = app
        self.on_quit = on_quit                     # "Menu" from the pause overlay
        self.info = info                           # e.g. "Encounter 3 | Score 2" during a run
        self.seats = seats
        self.labels = seats.labels()
        self.humans = seats.humans
        self.game = Game(seed, seats.seats)
        make_agent = agent_factory or (lambda seat: HeuristicAgent(seed * 10 + seat))
        self.agents = {seat: make_agent(seat) for seat in range(seats.seats) if seat not in self.humans}
        # Pacing is read live from the app unless a test pins it, so a delay
        # changed in Options takes effect in a match that is already running.
        self._ai_delay_override = None if ai_delay is None else config.clamp_ai_delay(ai_delay)
        self.on_finish = on_finish                 # called with the outcome when the match ends

        # Whose cards are face up: the active human. With several humans the
        # device is passed between them behind a "pass to ..." screen (S-14.2).
        self.viewer = self.humans[0] if self.humans else 0
        self.handoff_to = None

        # One card at a time: every engine action carries a single card
        # (Lead / Add / Defend / Transfer), so the player picks a card and
        # then picks where it goes.
        self.selected: Card | None = None
        self.message = ""                          # feedback, e.g. why a click was refused
        self.last_note = ""                        # description of the last action
        self.move_lines: list[str] = []            # every action so far, in order
        self.paused = False
        self.last_action_time = -1e9
        self.ai_action_times: list[float] = []     # when each AI action happened (S-12.5)
        self.prompt_count = 0                      # pile-on prompts shown to humans (S-13.3)
        self._prompt_key = None
        self.handoff_count = 0
        self.reveal_mode = False                   # Reveal button: the next seat click reveals
        self.show_moves = False                    # Moves button: the move list drop-down
        self.esc_menu = EscMenu(self.esc_entries())   # S-15.5: Esc on the table
        self.revealed_seen: list = []              # (card, seat, time) shown as a card
        self.revealed_count: int = 0               # how much of the engine history is known
        self.slide_from = None                     # (old defender, time) pairs slid from
        self.event_count: int = 0                  # engine events already read
        self.now: float = 0.0                      # the clock update() was given
        self.undo_stack: list = []                 # positions before each human decision (S-14.4)
        self.chips = 0                             # chips this match earned (shown at the end)
        self.finished_notified = False
        self.log = DrawLog()
        self.buttons: dict[str, Button] = {}
        self.art = getattr(app, "art", None) or CardArt()

    # ------------------------------------------------------------------ state helpers
    @property
    def ai_delay(self) -> float:
        """AI pacing (S-12.5, T-12.5.1): read live from the app, so a delay
        changed in Options takes effect in a match already running. Passing
        ai_delay= to the constructor pins it instead (tests do)."""
        if self._ai_delay_override is not None:
            return self._ai_delay_override
        return config.clamp_ai_delay(self.app.ai_delay)

    @ai_delay.setter
    def ai_delay(self, value: float) -> None:
        self._ai_delay_override = config.clamp_ai_delay(value)

    @property
    def human_to_act(self) -> bool:
        seat = self.game.decision_seat()
        return (seat is not None and seat in self.humans and seat == self.viewer
                and not self.paused and self.handoff_to is None and not self.game.state.finished)

    def legal(self) -> list:
        return self.game.legal_actions() if self.human_to_act else []

    def playable_cards(self) -> set:
        """Cards the viewer may play right now (any legal action carrying them)."""
        cards = set()
        for action in self.legal():
            if isinstance(action, (Lead, Add, Defend, Transfer, TrumpTransfer, RevealTransfer)):
                cards.add(action.card)
        return cards

    def sorted_hand(self) -> list[Card]:
        trump = self.game.state.trump_suit
        hand = list(self.game.state.hands[self.viewer])
        return sorted(hand, key=lambda c: (c.is_trump(trump), c.plain_sort_key))

    def layout(self, surface) -> Layout:
        return Layout(surface.get_width(), surface.get_height(), self.game.state.n_players, self.viewer)

    # ------------------------------------------------------------------ buttons
    def button_names(self) -> list[str]:
        """Only the buttons that do something right now (S-13.5)."""
        if self.handoff_to is not None:
            return []
        if self.game.state.phase == "over":
            return ["menu"]
        if self.paused:
            return ["resume", "options", "menu"]
        legal = self.legal()
        names = []
        if any(isinstance(a, Take) for a in legal):
            names.append("take")
        if any(isinstance(a, PassOffer) for a in legal):
            names.append("pass")
        if any(isinstance(a, RevealTransfer) for a in legal):
            names.append("reveal")
        if self.undo_stack:
            names.append("undo")
        names.append("pause")
        names.append("moves")
        return names

    def sync_buttons(self) -> None:
        names = self.button_names()
        rects = self.layout(self.app.screen).button_rects(names)
        self.buttons = {n: Button(n, _BUTTON_LABEL[n], rects[n]) for n in names}

    def press(self, name: str) -> None:
        if name == "take":
            self.submit(Take())
        elif name == "pass":
            self.submit(PassOffer())
        elif name == "reveal":
            self.reveal_mode = not self.reveal_mode
            self.message = ""
        elif name == "moves":
            self.show_moves = not self.show_moves
        elif name == "pause":
            self.paused = True
        elif name == "resume":
            self.paused = False
            self.message = ""
        elif name == "menu":
            if self.on_quit:
                self.on_quit()
            return
        elif name == "options":
            self.open_options()
            return
        elif name == "undo":
            self.undo()
            return
        self.sync_buttons()

    def open_options(self) -> None:
        """Options from the pause menu (S-15.4, T-15.4.1).

        The match is kept: Back returns to this same screen, still paused, so
        nothing is lost by looking at a setting mid-game.
        """
        from durak_ui.options_screen import OptionsScreen   # imported here to avoid a cycle
        self.app.switch(OptionsScreen(self.app, on_back=lambda: self.app.switch(self)))

    # ------------------------------------------------------------------ playing
    def toggle_select(self, card: Card) -> None:
        if not self.human_to_act:
            self.message = "It is not your turn."
            return
        if card not in self.playable_cards():
            self.message = f"{card} cannot be played now."
            return
        self.selected = None if self.selected == card else card
        self.message = ""
        self.sync_buttons()

    def defend_targets(self) -> set[int]:
        """Undefended attacks the selected card could beat (S-13.2, T-13.2.1)."""
        if self.selected is None:
            return set()
        return {a.target for a in self.legal() if isinstance(a, Defend) and a.card == self.selected}

    def pass_targets(self) -> set[int]:
        """Seats the selected card could be passed on to (S-07.1)."""
        if self.selected is None:
            return set()
        return {a.to for a in self.legal()
                if isinstance(a, (Transfer, TrumpTransfer, RevealTransfer)) and a.card == self.selected}

    def table_target(self) -> bool:
        """True when the selected card may be led or piled on (S-13.6)."""
        if self.selected is None:
            return False
        kinds = (Lead,) if self.game.state.phase == "lead" else (Add,)
        return any(isinstance(a, kinds) and a.card == self.selected for a in self.legal())

    def play_on_table(self) -> None:
        """Click on the table: lead, or pile on."""
        if self.selected is None:
            self.message = "Pick a card first."
            return
        action = Lead(self.selected) if self.game.state.phase == "lead" else Add(self.selected)
        self.submit(action)

    def defend_with(self, target: int) -> None:
        if self.selected is None:
            self.message = "Pick the card that beats it."
            return
        action = Defend(self.selected, target)
        if action in self.legal():
            self.submit(action)
        else:
            self.message = f"{self.selected} does not beat that card."

    def pass_on_to(self, seat: int) -> None:
        """Click another seat's box: pass the attack on (S-07.1, T-13.4)."""
        if self.selected is None:
            self.message = "Pick the card you pass on."
            return
        order = (RevealTransfer, Transfer, TrumpTransfer) if self.reveal_mode else (Transfer, TrumpTransfer, RevealTransfer)
        for kind in order:
            action = kind(self.selected, seat)
            if action in self.legal():
                self.submit(action)
                return
        self.message = f"You cannot pass {self.selected} to {self.labels[seat]}."

    def pair_rects_on_table(self, layout) -> list:
        """Where the pairs are drawn *right now*, sliding included (T-12.6.2).

        Both the drawing and the click hit-test go through this, so a click
        lands on the card the player can see rather than on where it will
        settle. Without that the two disagree for the length of a slide.
        """
        st = self.game.state
        now = layout.pair_rects(len(st.pairs), st.defender)
        if self.slide_from is None:
            return now
        old_seat, started = self.slide_from
        age = self.now - started
        if age >= config.SLIDE_SECONDS or old_seat == st.defender:
            return now
        before = layout.pair_rects(len(st.pairs), old_seat)
        k = max(0.0, age / config.SLIDE_SECONDS)
        moved = []
        for i, (ar, dr) in enumerate(now):
            if i < len(before):
                from_a, from_d = before[i]
                ar = (int(from_a[0] + (ar[0] - from_a[0]) * k),
                      int(from_a[1] + (ar[1] - from_a[1]) * k), ar[2], ar[3])
                dr = (int(from_d[0] + (dr[0] - from_d[0]) * k),
                      int(from_d[1] + (dr[1] - from_d[1]) * k), dr[2], dr[3])
            moved.append((ar, dr))
        return moved

    def click(self, pos) -> None:
        """One click: a hand card, an attack card, a seat box or the table."""
        layout = self.layout(self.app.screen)
        st = self.game.state
        if self.show_moves and contains(layout.table, pos):
            self.show_moves = False        # the drop-down covers the table: a click closes it
            return
        hand = self.sorted_hand()
        for card, rect in zip(hand, layout.hand_rects(len(hand))):
            if contains(rect, pos):
                self.toggle_select(card)
                return
        for i, ((attack, _defence), pair) in enumerate(zip(self.pair_rects_on_table(layout), st.pairs)):
            if pair.defence is None and contains(attack, pos):
                self.defend_with(i)
                return
        for seat, rect in layout.seats.items():
            if contains(rect, pos):
                self.pass_on_to(seat)
                return
        if contains(layout.table, pos):
            self.play_on_table()
    def submit(self, action, quiet: bool = False) -> bool:
        """Apply an action, checked against the engine's own legal list first."""
        seat = self.game.decision_seat()
        if action not in self.game.legal_actions():
            if not quiet and seat == self.viewer:
                self.message = f"{describe_action(action, seat, self.labels)} is not allowed now."
            return False
        if seat in self.humans:
            self._snapshot()              # S-14.4: Undo returns to before this decision
        self.game.apply(action)
        self._notice_transfers(self.now)   # T-12.6.2: start the slide at once
        self.last_note = describe_action(action, seat, self.labels)
        self.move_lines.append(self.last_note)
        self.selected = None
        self.reveal_mode = False
        self.message = ""
        self._after_action()
        self.sync_buttons()
        return True

    def _snapshot(self) -> None:
        """Remember the position before a human decision (S-14.4, T-14.4.1).

        The agents are copied with the game: their seeded streams decide what
        the AI does next, so restoring both replays the same reply instead of
        dealing a different one.
        """
        self.undo_stack.append(
            (copy.deepcopy(self.game), copy.deepcopy(self.agents), len(self.move_lines))
        )

    def undo(self) -> bool:
        """Step back to the position before the last human decision."""
        if not self.undo_stack:
            self.message = "Nothing to undo."
            return False
        self.game, self.agents, moves = self.undo_stack.pop()
        self.move_lines = self.move_lines[:moves]
        self.selected = None
        self.reveal_mode = False
        self.handoff_to = None
        self.paused = False
        self.message = ""
        self.last_action_time = -1e9
        self.ai_action_times.clear()
        self.chips = 0
        # finished_notified is deliberately left alone. Undoing past the end of
        # a match would otherwise let on_finish fire a second time for the same
        # match, and on_finish is the run layer's hook for awarding chips (E-05)
        # - twice would be twice the chips. Not reachable through the UI, since
        # Undo is not offered once the match is over, but the run layer must not
        # be able to trip over it.
        self.sync_buttons()
        return True

    def _notice_revealed(self, now: float) -> None:
        """Show each newly revealed trump on the table for REVEAL_SECONDS
        (S-12.7, T-12.7.1). After that it stays as a text line, so nothing is
        lost but the table is not cluttered. The engine keeps the whole history;
        this only decides what is worth drawing as a card."""
        st = self.game.state
        if len(st.revealed) > self.revealed_count:
            for card, seat in st.revealed[self.revealed_count:]:
                self.revealed_seen.append((card, seat, now))
            self.revealed_count = len(st.revealed)
        self.revealed_seen = [(c, s, t) for (c, s, t) in self.revealed_seen
                              if now - t < config.REVEAL_SECONDS]

    def _notice_transfers(self, now: float) -> None:
        """Remember the defender the pairs are sliding *from* (T-12.6.2).

        The trigger is the defender changing, not a card moving: a transfer
        discards a card from the defender's hand and hands the defence on, and
        since the pairs are laid out from the defender's seat they jump to a
        new place. Both events that change the defender count, "transfer" and
        "reveal"; the log names the old defender as "seat" (the fired hook uses
        "frm"), so read the log rather than the hook.
        """
        events = self.game.events
        for event in events[self.event_count:]:
            if event["type"] in ("transfer", "reveal"):
                self.slide_from = (event["seat"], now)
        self.event_count = len(events)

    def _after_action(self) -> None:
        st = self.game.state
        if st.phase == "over":
            self._finish()
            return
        seat = self.game.decision_seat()
        if seat in self.humans and len(self.humans) > 1 and seat != self.viewer:
            self.handoff_to = seat          # S-14.2: hand the device over
        self._note_prompt()

    def _prompt(self) -> str | None:
        """The question a pile-on offer puts to the player (S-13.3, T-13.3.1).

        Shown as a panel because it is a yes/no decision with two buttons;
        answering closes it. Nothing is shown for a prompt the player cannot
        answer, so an AI-only offer never blocks the table.
        """
        st = self.game.state
        if st.phase != "offer":
            return None
        if st.offer_pos >= len(st.offer_queue):
            return None
        seat = st.offer_queue[st.offer_pos]
        if seat not in self.humans:
            return None
        if seat != self.viewer and len(self.humans) > 1:
            return None                     # S-14.2: the device is handed over first
        if st.offer_pos == 0:
            return f"{self.labels[seat]}: pile on, or pass the attack on?"
        return f"{self.labels[seat]}: pile on, or stop?"

    def _finish(self) -> None:
        st = self.game.state
        self.chips = chips_from_cards(st.beaten[self.viewer], st.taken[self.viewer])
        if self.on_finish is not None and not self.finished_notified:
            self.finished_notified = True
            self.on_finish(self.game.outcome)

    def _note_prompt(self) -> None:
        """Count the pile-on offers a human is shown (S-13.3, T-13.3.1).

        Counts what _prompt() actually returns, so the number can never
        disagree with what is drawn. Called after an action and from update(),
        so a prompt that arrives some other way - an undo, or a screen that
        started mid-offer - is still counted once.
        """
        st = self.game.state
        if self._prompt() is None:
            return
        seat = st.offer_queue[st.offer_pos]
        key = (st.turn_number, seat, st.offer_pos, len(st.pairs))
        if key != self._prompt_key:
            self._prompt_key = key
            self.prompt_count += 1

    def accept_handoff(self) -> None:
        if self.handoff_to is None:
            return
        self.viewer = self.handoff_to
        self.handoff_to = None
        self.handoff_count += 1
        self.selected = None
        self.reveal_mode = False
        self.message = ""
        self.sync_buttons()

    # ------------------------------------------------------------------ events
    def handle_event(self, event) -> None:
        if self.esc_menu.open:
            # The menu takes the whole screen while it is up: Esc closes it,
            # an entry acts, and a click elsewhere dismisses it.
            self.esc_menu.handle(event)
            return
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.open_esc_menu()
            return
        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            return
        self.sync_buttons()
        for name, button in self.buttons.items():
            if button.hit(event.pos):
                self.press(name)
                return
        if self.handoff_to is not None:
            self.accept_handoff()          # S-14.2: any click takes the device
            return
        if self.paused or self.game.state.phase == "over":
            return
        self.click(event.pos)

    def open_esc_menu(self) -> None:
        """Esc opens the menu (S-15.5).

        The menu freezes the game while it is open - update() returns early -
        rather than setting `paused`. Tying the two together left the game
        paused with no indication once the menu closed, because only the Resume
        entry unpaused. Freezing on open and thawing on close means any way of
        closing it behaves the same.
        """
        self.esc_menu.toggle()

    def esc_entries(self) -> list:
        from durak_ui.menu import MainMenuScreen   # imported here to avoid a cycle
        # The Resume entry closes the menu through a lambda: esc_entries() runs
        # while esc_menu is still being built, so reading self.esc_menu.close
        # here would not exist yet.
        return [
            ("resume", "Resume", lambda: self.esc_menu.close()),
            ("options", "Options", self.open_options),
            ("menu", "Main menu", lambda: self.app.switch(MainMenuScreen(self.app))),
        ]

    def update(self, now: float) -> None:
        """AI pacing (S-12.5, T-12.5.1): one AI action per ai_delay seconds."""
        self.now = now
        if self.esc_menu.open:
            return                          # S-15.5: the menu freezes the table
        if self.paused or self.handoff_to is not None or self.game.state.phase == "over":
            return
        self._notice_revealed(now)
        self._notice_transfers(now)
        self._note_prompt()
        seat = self.game.decision_seat()
        if seat is None:
            return
        if seat in self.humans:
            if seat != self.viewer and len(self.humans) > 1:
                self.handoff_to = seat
            return
        if now - self.last_action_time < self.ai_delay:
            return
        legal = self.game.legal_actions()
        if not legal:
            return  # pragma: no cover - the engine always leaves an option
        action = self.agents[seat].act(view_for(self.game, seat), legal)
        if action not in legal:
            action = legal[0]
        self.ai_action_times.append(now)
        self.last_action_time = now
        self.submit(action, quiet=True)

    # ------------------------------------------------------------------ drawing
    def draw(self, surface) -> None:
        self.log.clear()
        self.sync_buttons()
        surface.fill(config.BACKGROUND)
        st = self.game.state
        layout = self.layout(surface)
        view = view_for(self.game, self.viewer)
        self.draw_top(surface, layout, view)
        self.draw_seats(surface, layout, view)
        self.draw_deck_and_trump(surface, layout, view)
        self.draw_table(surface, layout, view)
        if self.show_moves:
            self.draw_moves(surface, layout)
        self.draw_message(surface, layout)
        if self.handoff_to is None:
            self.draw_hand(surface, layout)      # S-14.2: the active seat's hand only
        if self.handoff_to is not None:
            self.draw_handoff(surface)
        elif self.paused:
            self.draw_pause(surface)
        elif self._prompt() is not None:
            self.draw_prompt(surface)        # S-13.3: the offer's yes/no question
        elif st.phase == "over":
            self.draw_over(surface)
        if self.esc_menu.open:
            self.esc_menu.draw(surface, self.log)   # S-15.5: over everything else
        for button in self.buttons.values():
            button.draw(surface, self.log)

    def draw_top(self, surface, layout: Layout, view) -> None:
        x, y, w, h = layout.indicator
        draw_text(surface, "Trump", (x, y, w // 2, h), 22, config.TEXT, align="left",
                  log=self.log, kind="trump")
        if view.trump_suit is not None:
            draw_suit(surface, view.trump_suit, (x + w * 0.74, y + h / 2), h * 0.8)
        seat = self.game.decision_seat()
        who = self.labels[seat] if seat is not None else "-"
        draw_text(surface, f"{who} {_PHASE_TEXT.get(view.phase, view.phase)}", layout.status, 22,
                  config.TEXT, log=self.log, kind="status")
        if self.info:
            draw_text(surface, self.info, layout.info, 22, config.TEXT_DIM, log=self.log, kind="info")

    def draw_seats(self, surface, layout: Layout, view) -> None:
        decision = self.game.decision_seat()
        passing = self.pass_targets()               # S-13.6: where the selected card can go
        for seat, rect in layout.seats.items():
            x, y, w, _h = rect
            pygame.draw.rect(surface, config.PANEL, rect, border_radius=8)
            edge = config.GLOW if seat in passing else (config.HIGHLIGHT if seat == decision else config.TEXT_DIM)
            pygame.draw.rect(surface, edge, rect, width=2, border_radius=8)
            draw_text(surface, self.labels[seat], (x, y + 2, w, 22), 20, config.TEXT,
                      log=self.log, kind="seat_label", seat=seat)
            draw_text(surface, f"{view.hand_sizes[seat]} cards", (x, y + 22, w, 20), 18,
                      config.TEXT_DIM, log=self.log, kind="seat_count", seat=seat)
            known = sorted(view.known.get(seat, []), key=lambda c: c.plain_sort_key)
            if known:  # S-33.1: only the cards this seat was actually shown
                draw_text(surface, " ".join(c.label for c in known), (x, y + 42, w, 20), 18,
                          config.RETURNED, log=self.log, kind="shown", seat=seat)
            self.log.add("opponent", rect, seat=seat)

    def draw_deck_and_trump(self, surface, layout: Layout, view) -> None:
        x, y, w, h = layout.deck
        surface.blit(self.art.back(w, h), (x, y))
        self.log.add("deck", (x, y, w, h), text=str(view.deck_count))
        draw_text(surface, str(view.deck_count), (x, y + h, w, 20), 18, config.TEXT_DIM,
                  log=self.log, kind="deck_count")
        tx, ty, tw, th = layout.trump_card
        if view.trump_card is not None:
            surface.blit(self.art.face(view.trump_card, tw, th), (tx, ty))
            self.log.add("trump", (tx, ty, tw, th), card=view.trump_card.label)
        elif view.trump_suit is not None:
            pygame.draw.rect(surface, config.PANEL, (tx, ty, tw, th), border_radius=6)
            draw_suit(surface, view.trump_suit, (tx + tw / 2, ty + th / 2), th * 0.5)
            self.log.add("trump", (tx, ty, tw, th), text=view.trump_suit.name)

    def draw_table(self, surface, layout: Layout, view) -> None:
        st = self.game.state
        x, y, w, h = layout.cap_indicator
        draw_text(surface, f"Defended {st.defended_count} of {st.cap}", (x, y, w, h), 20,
                  config.TEXT_DIM, log=self.log, kind="cap")
        targets = self.defend_targets()
        pairs_now = self.pair_rects_on_table(layout)
        for i, (pair, (ar, dr)) in enumerate(zip(st.pairs, pairs_now)):
            surface.blit(self.art.face(pair.attack.card, ar[2], ar[3]), ar[:2])
            mark = "target" if i in targets else None
            if mark:
                pygame.draw.rect(surface, _OUTLINE[mark], ar, width=3, border_radius=6)
            self.log.add("table_attack", ar, card=pair.attack.card.label, seat=pair.attack.seat, mark=mark)
            if pair.defence is not None:
                surface.blit(self.art.face(pair.defence, dr[2], dr[3]), dr[:2])
                self.log.add("table_defence", dr, card=pair.defence.label, seat=pair.defender)
        for j, (card, seat) in enumerate(st.revealed):
            draw_text(surface, f"Revealed {card} to {self.labels[seat]}",
                      (x, y + 24 + j * 22, w, 20), 18, config.HIGHLIGHT, align="left",
                      log=self.log, kind="revealed", seat=seat)
        # S-12.7: the newest reveals are drawn as a card for a moment, then
        # settle to the text lines above.
        for i, (card, seat, _t) in enumerate(self.revealed_seen):
            rw = int(layout.table[2] * 0.16)
            rh = int(rw * CARD_RATIO)
            rx = layout.table[0] + layout.table[2] - rw - 8 - i * (rw + 8)
            ry = layout.table[1] + 8
            surface.blit(self.art.face(card, rw, rh), (rx, ry))
            pygame.draw.rect(surface, config.HIGHLIGHT, (rx, ry, rw, rh), width=2, border_radius=5)
            self.log.add("revealed_card", (rx, ry, rw, rh), card=card.label, seat=seat)
        if self.table_target():                     # S-13.6: the table takes the selected card
            pygame.draw.rect(surface, config.GLOW, layout.table, width=3, border_radius=10)
            self.log.add("table_glow", layout.table, mark="target")

    def draw_moves(self, surface, layout: Layout) -> None:
        """The move list as a drop-down over the table (S-12.10, T-12.14.1).

        Newest last; as many lines as fit, so a long match never overflows.
        """
        x, y, w, h = layout.table
        pygame.draw.rect(surface, config.PANEL, (x, y, w, h), border_radius=10)
        pygame.draw.rect(surface, config.TEXT_DIM, (x, y, w, h), width=2, border_radius=10)
        draw_text(surface, "Moves - newest last", (x, y + 4, w, 22), 18, config.TEXT_DIM,
                  log=self.log, kind="moves_title")
        row, top = 22, y + 28
        fit = max(1, (y + h - top - 6) // row)
        lines = self.move_lines[-fit:]
        for i, line in enumerate(lines):
            draw_text(surface, f"{len(self.move_lines) - len(lines) + i + 1}. {line}",
                      (x + 8, top + i * row, w - 16, row - 2), 18, config.TEXT, align="left",
                      log=self.log, kind="move")

    def draw_hand(self, surface, layout: Layout) -> None:
        hand = self.sorted_hand()
        legal = self.playable_cards() if self.human_to_act else set()
        for card, rect in zip(hand, layout.hand_rects(len(hand))):
            surface.blit(self.art.face(card, rect[2], rect[3]), rect[:2])
            mark, colour = None, None
            if card == self.selected:
                mark, colour = "selected", _OUTLINE["selected"]
            elif card in legal:
                mark, colour = "legal", _OUTLINE["legal"]
            if mark:
                pygame.draw.rect(surface, colour, rect, width=3, border_radius=6)
            self.log.add("hand", rect, card=card.label, seat=self.viewer, mark=mark)

    def draw_message(self, surface, layout: Layout) -> None:
        text = self.message or self.last_note
        if text:
            draw_text(surface, text, layout.message, 20,
                      config.WARNING if self.message else config.TEXT_DIM,
                      log=self.log, kind="message")

    def _panel(self, surface, title: str, lines: list[str], colour=config.TEXT) -> None:
        w, h = surface.get_size()
        px, py, pw, ph = w // 6, h // 4, w * 2 // 3, h // 2
        pygame.draw.rect(surface, config.PANEL, (px, py, pw, ph), border_radius=14)
        pygame.draw.rect(surface, colour, (px, py, pw, ph), width=2, border_radius=14)
        draw_text(surface, title, (px, py + 24, pw, 50), 40, colour, log=self.log, kind="overlay")
        for i, line in enumerate(lines):
            draw_text(surface, line, (px, py + 90 + i * 34, pw, 30), 24, config.TEXT_DIM,
                      log=self.log, kind="overlay")

    def draw_handoff(self, surface) -> None:
        self._panel(surface, "Pass the device",
                    [f"{self.labels[self.handoff_to]}, it is your turn.", "Click anywhere to continue."],
                    config.HIGHLIGHT)

    def draw_prompt(self, surface) -> None:
        self._panel(surface, "Pile on?", [self._prompt()], config.HIGHLIGHT)

    def draw_pause(self, surface) -> None:
        self._panel(surface, "Paused", ["Resume or go back to the menu below."])

    def draw_over(self, surface) -> None:
        outcome = self.game.outcome
        lines = []
        if outcome.winner == self.viewer:
            lines.append("You went out first - you win the match.")
        elif outcome.durak == self.viewer:
            lines.append("You are the durak - you lose the match.")
        else:
            lines.append(f"{self.labels[outcome.winner]} went out first.")
        lines.append(f"Your place: {outcome.place(self.viewer) or '-'} of {self.game.state.n_players}")
        lines.append(f"Chips earned: {self.chips}")
        self._panel(surface, "Match over", lines, config.HIGHLIGHT)
