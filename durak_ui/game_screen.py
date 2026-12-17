"""The game table screen: rendering, human input, AI pacing, hot-seat handoff,
pause and game over (F-12, F-13, F-14, F-15).

Human input is "click cards, then click the target":
  - click hand cards to select / unselect them (only playable cards respond)
  - click the table to attack, add cards (pile-on) or transfer with the selection
  - click an unbeaten attack card to defend it with the one selected card
  - buttons: Take, Reveal (selected trump, or the only one), Pass
Every human action is checked with the engine first; a rejected one only
shows its reason and changes nothing.
"""

import pygame

from durak_engine import actions as A
from durak_engine.cards import Card, sort_key
from durak_engine.game import Game
from durak_engine.legal import AttackOption, TransferOption
from durak_engine.state import DEFEND, OFFER, OPEN
from durak_ai.agents import HeuristicAgent
from durak_ai.match import AIController, HumanController, Match
from durak_ui import config
from durak_ui.cards_art import CARD_RATIO, draw_suit
from durak_ui.drawlog import DrawLog
from durak_ui.layout import Layout
from durak_ui.seats import HUMAN, SeatConfig
from durak_ui.widgets import Button, describe, draw_text, reason_text

SUIT_NAMES = {"S": "Spades", "H": "Hearts", "D": "Diamonds", "C": "Clubs"}


def contains(rect, pos) -> bool:
    x, y, w, h = rect
    return x <= pos[0] < x + w and y <= pos[1] < y + h


class GameScreen:
    def __init__(self, app, seats: SeatConfig, seed: int, ai_delay: float | None = None,
                 on_finish=None, agent_factory=None, info: str = "", on_quit=None):
        self.app = app
        self.on_quit = on_quit                     # "Quit to menu" from the pause overlay
        self.info = info                           # e.g. "Encounter 3 | Score 2" during a run
        self.seats = seats
        self.labels = seats.labels()
        self.humans = seats.humans
        self.game = Game(seats.seats, seed)
        make_agent = agent_factory or (lambda seat: HeuristicAgent(seed * 10 + seat))
        self.controllers = [HumanController() if kind == HUMAN else AIController(make_agent(seat))
                            for seat, kind in enumerate(seats.kinds)]
        self.match = Match(self.game, self.controllers)
        self.ai_delay = config.clamp_ai_delay(app.ai_delay if ai_delay is None else ai_delay)
        self.on_finish = on_finish                 # called with the durak seat when the player leaves

        # Whose cards are face up: the active human. With several humans the device is
        # passed between them behind a "pass to ..." screen (S-14.2).
        self.viewer = self.humans[0] if self.humans else 0
        self.handoff_to = self.humans[0] if len(self.humans) > 1 else None

        self.selected: list[Card] = []
        self.message = ""                           # feedback, e.g. why a click was refused
        self.last_note = ""                         # description of the last action
        self.paused = False
        self.last_action_time = -1e9
        self.ai_action_times: list[float] = []      # when each AI action happened (S-12.5)
        self.prompt_count = 0                       # pile-on prompts shown to humans (S-13.3)
        self._prompt_key = None
        self.handoff_count = 0
        self.returned_cards: set[Card] = set()      # viewer's cards that just came back (S-13.2)
        self.returned_counts: dict[int, int] = {}   # other seats: how many came back
        self._turn_seen = self.game.state.turn
        self.log = DrawLog()
        self.buttons: dict[str, Button] = {}

    # ------------------------------------------------------------------ state helpers
    @property
    def human_to_act(self) -> bool:
        seat = self.game.to_act
        return (not self.game.over and not self.paused and self.handoff_to is None
                and seat in self.humans and seat == self.viewer)

    def legal(self) -> list:
        return self.game.legal() if self.human_to_act else []

    def playable_cards(self) -> set:
        cards = set()
        for option in self.legal():
            if isinstance(option, (AttackOption, TransferOption)):
                cards.update(option.pool)
            elif isinstance(option, (A.Defend, A.Reveal)):
                cards.add(option.card)
        return cards

    def layout(self, surface) -> Layout:
        return Layout(surface.get_width(), surface.get_height(), self.game.players, self.viewer)

    # ------------------------------------------------------------------ updating
    def update(self, now: float) -> None:
        if self.paused or self.game.over:
            return
        self._note_turn_change()
        seat = self.game.to_act
        if seat in self.humans:
            if seat != self.viewer and self.handoff_to is None:
                self.handoff_to = seat                     # hide everything until confirmed
                self.selected = []
            self._note_prompt()
            return
        if self.ai_delay == 0:
            while not self.game.over and self.game.to_act not in self.humans:
                self._ai_step(now)                         # resolve the whole AI turn this frame
        elif now - self.last_action_time >= self.ai_delay:
            self._ai_step(now)
        self._note_turn_change()
        self._note_prompt()

    def _ai_step(self, now: float) -> None:
        before = len(self.game.log)
        self.match.step()
        if len(self.game.log) > before:
            self.last_note = describe(self.game.log[-1], self.labels)
            self.last_action_time = now
            self.ai_action_times.append(now)

    def _note_turn_change(self) -> None:
        """When a turn ends, remember which cards went back to whom (S-13.2)."""
        state = self.game.state
        if state.turn == self._turn_seen:
            return
        self._turn_seen = state.turn
        result = self.game.view(self.viewer).last_result or {"returned": []}
        self.returned_cards = {c for c in self.game.state.hands[self.viewer]
                               if [self.viewer, str(c)] in result["returned"]}
        self.returned_counts = {}
        for owner, _ in result["returned"]:
            if owner != self.viewer:
                self.returned_counts[owner] = self.returned_counts.get(owner, 0) + 1

    def _note_prompt(self) -> None:
        """Count each new pile-on offer made to the human once (S-13.3)."""
        if self.game.state.phase == OFFER and self.human_to_act:
            key = len(self.game.log)
            if key != self._prompt_key:
                self._prompt_key = key
                self.prompt_count += 1

    # ------------------------------------------------------------------ input
    def handle_event(self, event) -> None:
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE and not self.game.over:
            self.set_paused(not self.paused)
            return
        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            if self.handoff_to is not None and event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                self._confirm_handoff()
            return
        pos = event.pos
        if self.paused:
            if "resume" in self.buttons and self.buttons["resume"].hit(pos):
                self.set_paused(False)
            elif "quit" in self.buttons and self.buttons["quit"].hit(pos):
                self._quit()
            return
        if self.game.over:
            if "continue" in self.buttons and self.buttons["continue"].hit(pos):
                self._leave()
            return
        if self.handoff_to is not None:
            self._confirm_handoff()
            return
        self.click(pos)

    def set_paused(self, paused: bool) -> None:
        self.paused = paused
        if not paused:
            self.last_action_time = self.app.now()     # restart pacing: no instant AI move on resume

    def _confirm_handoff(self) -> None:
        self.viewer, self.handoff_to = self.handoff_to, None
        self.selected = []
        self.returned_cards = set()
        self.handoff_count += 1

    def _leave(self) -> None:
        """After game over: report the durak."""
        if self.on_finish:
            self.on_finish(self.game.durak)

    def _quit(self) -> None:
        """Abandon the game from the pause overlay: nothing is scored."""
        if self.on_quit:
            self.on_quit()
        else:
            from durak_ui.menu import MainMenuScreen
            self.app.switch(MainMenuScreen(self.app))

    def click(self, pos) -> None:
        """A left click on the table screen."""
        if not self.human_to_act:
            self.message = "Wait for your move."
            return
        for name, button in self.buttons.items():
            if button.hit(pos):
                self.press(name)
                return
        surface = self.app.screen
        lay = self.layout(surface)
        hand = self.sorted_hand()
        for card, rect in reversed(list(zip(hand, lay.hand_rects(len(hand))))):
            if contains(rect, pos):                      # topmost card first
                self.toggle(card)
                return
        pairs = lay.pair_rects(len(self.game.state.table))
        for index, (attack_rect, defence_rect) in reversed(list(enumerate(pairs))):
            if contains(attack_rect, pos) or (self.game.state.table[index].defence and contains(defence_rect, pos)):
                self.defend_target(index)
                return
        if contains(lay.table, pos):
            self.play_selection()

    def toggle(self, card: Card) -> None:
        if card in self.selected:
            self.selected.remove(card)
        elif card in self.playable_cards():
            self.selected.append(card)
            self.message = ""
        else:
            self.message = "That card can't be played right now."

    def play_selection(self) -> None:
        """Clicked the table: attack / add cards, or (as defender) transfer."""
        if not self.selected:
            self.message = "Pick cards first, then click the table."
            return
        seat, cards = self.viewer, tuple(self.selected)
        if self.game.state.phase in (OPEN, OFFER):
            self.submit(A.Attack(seat, cards))
        else:
            self.submit(A.Transfer(seat, cards))

    def defend_target(self, index: int) -> None:
        if self.game.state.phase != DEFEND:
            self.play_selection()                       # clicking a card on the table = the table
            return
        if len(self.selected) != 1:
            self.message = "Pick exactly one card to beat that attack."
            return
        self.submit(A.Defend(self.viewer, self.selected[0], index))

    def press(self, name: str) -> None:
        seat = self.viewer
        if name == "take":
            self.submit(A.Take(seat))
        elif name == "pass":
            self.submit(A.Pass(seat))
        elif name == "reveal":
            reveals = [o for o in self.legal() if isinstance(o, A.Reveal)]
            chosen = [o for o in reveals if o.card in self.selected]
            if len(chosen) == 1 or len(reveals) == 1:
                self.submit((chosen or reveals)[0])
            else:
                self.message = "Select the trump you want to show, then press Reveal."

    def submit(self, action) -> None:
        """Check with the engine; refuse with a reason, or play it at once."""
        reason = self.game.check(action)
        if reason:
            self.message = reason_text(reason)
            return
        self.controllers[self.viewer].submit(action)
        self.match.step()
        self.last_note = describe(action, self.labels)
        self.selected, self.message = [], ""
        self.returned_cards = set()
        self.last_action_time = self.app.now()
        self._note_turn_change()
        self._note_prompt()

    # ------------------------------------------------------------------ drawing
    def sorted_hand(self) -> list[Card]:
        return sorted(self.game.state.hands[self.viewer], key=lambda c: sort_key(c, self.game.state.trump))

    def draw(self, surface) -> None:
        self.log.clear()
        self.buttons = {}
        surface.fill(config.BACKGROUND)
        lay = self.layout(surface)
        view = self.game.view(self.viewer)
        self.draw_indicator(surface, lay, view)
        if self.handoff_to is not None:
            self.draw_handoff(surface)
            return
        self.draw_status(surface, lay, view)
        if self.info:
            draw_text(surface, self.info, lay.info, 22, config.TEXT_DIM, log=self.log, kind="info")
        self.draw_seats(surface, lay, view)
        self.draw_deck(surface, lay, view)
        self.draw_table(surface, lay, view)
        self.draw_hand(surface, lay, view)
        self.draw_buttons(surface, lay)
        if self.message:
            draw_text(surface, self.message, lay.message, 24, config.WARNING, log=self.log, kind="message")
        elif self.last_note:
            draw_text(surface, self.last_note, lay.message, 24, config.TEXT_DIM, log=self.log, kind="note")
        if self.game.over:
            self.draw_game_over(surface)
        elif self.paused:
            self.draw_pause(surface)

    def card(self, surface, card, rect, kind, seat=None, mark=None) -> None:
        x, y, w, h = rect
        surface.blit(self.app.art.face(card, w, h), (x, y))
        colour = {"selected": config.SELECTED, "legal": config.HIGHLIGHT,
                  "returned": config.RETURNED, "target": config.HIGHLIGHT}.get(mark)
        if colour:
            pygame.draw.rect(surface, colour, rect, width=3, border_radius=6)
        self.log.add(kind, rect, card=str(card), seat=seat, mark=mark)

    def back(self, surface, rect, kind, seat=None) -> None:
        x, y, w, h = rect
        surface.blit(self.app.art.back(w, h), (x, y))
        self.log.add(kind, rect, seat=seat)

    def draw_indicator(self, surface, lay, view) -> None:
        """Trump suit, visible in every frame of a game (S-12.3)."""
        x, y, w, h = lay.indicator
        pygame.draw.rect(surface, config.PANEL, lay.indicator, border_radius=6)
        draw_text(surface, f"Trump: {SUIT_NAMES[view.trump]}", (x + 4, y, w - 40, h), 24, align="left")
        pygame.draw.circle(surface, (250, 248, 240), (x + w - 18, y + h // 2), 12)
        draw_suit(surface, view.trump, (x + w - 18, y + h // 2), 16)
        self.log.add("trump_indicator", lay.indicator, text=view.trump)

    def draw_status(self, surface, lay, view) -> None:
        seat = view.to_act
        if self.game.over:
            text = "Game over"
        elif self.human_to_act:
            text = {OPEN: "Your attack: pick cards of one rank, then click the table",
                    OFFER: "Add cards of a rank on the table, or Pass",
                    DEFEND: "Defend: pick a card, then click the attack it beats"}[view.phase]
            if len(self.humans) > 1:
                text = f"{self.labels[self.viewer]}: {text}"
        else:
            text = f"{self.labels[seat]} is thinking..."
        draw_text(surface, text, lay.status, 26, log=self.log, kind="status")

    def draw_seats(self, surface, lay, view) -> None:
        for seat, rect in lay.seats.items():
            x, y, w, h = rect
            colour = config.FELT_DARK if seat != view.defender else (90, 50, 40)
            pygame.draw.rect(surface, colour, rect, border_radius=8)
            role = " (defending)" if seat == view.defender else " (leads)" if seat == view.attacker else ""
            draw_text(surface, self.labels[seat] + role, (x, y + 2, w, 20), 20, log=self.log, kind="seat_label")
            count = view.hand_sizes[seat]
            mini_w = max(14, min(26, int(w * 0.16)))
            mini = (mini_w, int(mini_w * CARD_RATIO))
            for i in range(min(count, 5)):                        # a few backs, never faces
                self.back(surface, (x + 6 + i * 6, y + 24, *mini), "opponent", seat)
            draw_text(surface, f"{count} cards", (x + 36 + mini_w, y + 24, 70, 22), 20, align="left")
            shown = [c for s, c in view.revealed if s == seat]
            for i, card in enumerate(dict.fromkeys(shown)):       # revealed trump (S-12.3)
                rr = (x + w - (i + 1) * (mini[0] + 6), y + 22, mini[0] + 2, mini[1] + 2)
                self.card(surface, card, rr, "revealed", seat=seat, mark="target")
            if self.returned_counts.get(seat):
                draw_text(surface, f"+{self.returned_counts[seat]} back", (x + 36 + mini_w, y + 44, 80, 18), 18,
                          config.RETURNED, align="left", log=self.log, kind="returned_badge")

    def draw_deck(self, surface, lay, view) -> None:
        if view.deck_count > 1:                                   # the face-down part of the deck
            self.back(surface, lay.deck, "deck")
        if view.trump_card is not None:                           # face-up bottom card, fully visible
            self.card(surface, view.trump_card, lay.trump_card, "trump_card")
        x, y, w, h = lay.deck
        draw_text(surface, f"Deck: {view.deck_count}", (x, y - 22, w + 40, 20), 20, align="left",
                  log=self.log, kind="deck_count")

    def draw_table(self, surface, lay, view) -> None:
        pygame.draw.rect(surface, config.FELT_DARK, lay.table, border_radius=12)
        if view.table:
            draw_text(surface, f"Defended {view.defences} of {view.cap}", lay.cap_indicator, 24,
                      align="left", log=self.log, kind="cap")
        defending = self.human_to_act and view.phase == DEFEND
        for (attack, by, defence), (a_rect, d_rect) in zip(view.table, lay.pair_rects(len(view.table))):
            self.card(surface, attack, a_rect, "table_attack", seat=by,
                      mark="target" if defending and defence is None else None)
            if defence is not None:
                self.card(surface, defence, d_rect, "table_defence", seat=view.defender)

    def draw_hand(self, surface, lay, view) -> None:
        hand = self.sorted_hand()
        playable = self.playable_cards()
        shown = {c for s, c in view.revealed if s == self.viewer}
        for card, rect in zip(hand, lay.hand_rects(len(hand))):
            mark = ("selected" if card in self.selected else "returned" if card in self.returned_cards
                    else "legal" if card in playable else "revealed" if card in shown else None)
            if card in self.selected:
                rect = (rect[0], rect[1] - 10, rect[2], rect[3])   # lift selected cards
            self.card(surface, card, rect, "hand", seat=self.viewer, mark=mark)
        if not hand:
            draw_text(surface, "No cards left", lay.hand_area, 28, config.TEXT_DIM)

    def draw_buttons(self, surface, lay) -> None:
        """Take / Reveal / Pass appear only when that action is legal (T-13.1.2)."""
        legal = self.legal()
        names = []
        if any(isinstance(o, A.Take) for o in legal):
            names.append("take")
        if any(isinstance(o, A.Reveal) for o in legal):
            names.append("reveal")
        if any(isinstance(o, A.Pass) for o in legal):
            names.append("pass")
        labels = {"take": "Take", "reveal": "Reveal", "pass": "Pass"}
        for name, rect in lay.button_rects(names).items():
            self.buttons[name] = Button(name, labels[name], rect)
            self.buttons[name].draw(surface, self.log)

    def panel(self, surface, lines: list[str], kind: str) -> pygame.Rect:
        w, h = surface.get_size()
        rect = pygame.Rect(w // 2 - 260, h // 2 - 110, 520, 220)
        shade = pygame.Surface((w, h), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 150))
        surface.blit(shade, (0, 0))
        pygame.draw.rect(surface, config.PANEL, rect, border_radius=12)
        for i, line in enumerate(lines):
            draw_text(surface, line, (rect.x, rect.y + 20 + i * 38, rect.w, 34), 34 if i == 0 else 26,
                      log=self.log, kind=kind)
        return rect

    def draw_game_over(self, surface) -> None:
        durak = self.game.durak
        name = self.labels[durak]
        title = "You are the durak!" if name == "You" else f"{name} is the durak!"
        rect = self.panel(surface, [title, "Game over"], "game_over")
        self.buttons = {"continue": Button("continue", "Continue", (rect.centerx - 80, rect.bottom - 60, 160, 40))}
        self.buttons["continue"].draw(surface, self.log)

    def draw_pause(self, surface) -> None:
        rect = self.panel(surface, ["Paused", "Press Esc to resume"], "pause")
        self.buttons = {"resume": Button("resume", "Resume", (rect.centerx - 170, rect.bottom - 60, 160, 40)),
                        "quit": Button("quit", "Quit to menu", (rect.centerx + 10, rect.bottom - 60, 160, 40))}
        for button in self.buttons.values():
            button.draw(surface, self.log)

    def draw_handoff(self, surface) -> None:
        """Nothing private is drawn: only who should take the device next (S-14.2)."""
        w, h = surface.get_size()
        name = self.labels[self.handoff_to]
        draw_text(surface, f"Pass the device to {name}", (0, h // 2 - 50, w, 50), 44, log=self.log, kind="handoff")
        draw_text(surface, "Click or press Enter when ready", (0, h // 2 + 10, w, 30), 26, config.TEXT_DIM,
                  log=self.log, kind="handoff")
