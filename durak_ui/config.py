"""UI settings in one place (the window is resizable; see the rebuild note
in ticket-status.md - the window-size question is settled as resizable with
a minimum)."""

WINDOW_TITLE = "durak-rogue"
WINDOW_SIZE = (1280, 720)      # size the window opens at
MIN_WINDOW_SIZE = (800, 600)   # the window is never allowed smaller than this
FPS = 60                       # frames per second for the main loop

# AI pacing (S-12.5): seconds between consecutive AI actions, 0 to 2.0.
AI_DELAY = 0.6
AI_DELAY_RANGE = (0.0, 2.0)

# A transferred attack slides to the new defender's side this long (T-12.6.2).
SLIDE_SECONDS = 0.35

# A revealed trump is drawn as a card for this long, then becomes text (S-12.7).
REVEAL_SECONDS = 2.0

# Colours
BACKGROUND = (22, 92, 56)      # table-felt green
FELT_DARK = (16, 70, 42)
TEXT = (240, 240, 230)
TEXT_DIM = (180, 200, 185)
HIGHLIGHT = (255, 215, 64)     # legal / selectable cards
SELECTED = (80, 200, 255)      # cards the player has picked
GLOW = (60, 150, 195)          # softer: the table and seats a selected card can go to
RETURNED = (120, 230, 120)     # cards that came back to the player
WARNING = (255, 120, 100)
BUTTON = (40, 60, 90)
BUTTON_HOVER = (60, 90, 130)
PANEL = (10, 30, 20)


def clamp_ai_delay(seconds: float) -> float:
    low, high = AI_DELAY_RANGE
    return max(low, min(high, seconds))