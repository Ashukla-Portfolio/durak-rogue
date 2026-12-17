# Manual test checklist (for Solgareth)

Everything else in E-01 to E-05 is checked automatically (`python -m pytest`, plus
`python -m pytest -m epic_end` and `python tools/benchmark.py`). These are the checks a
machine here could not do, or that need your judgement.

## Must do (tickets stay PARTIAL until done)

| # | Ticket | What to do | Pass when |
|---|---|---|---|
| 1 | S-02.2 / T-02.2.1 | Push the repo to GitHub. Then push a commit that adds a failing test (e.g. `assert False` in a new test file), then revert it. | The CI run for the failing commit is red; the run after the revert is green. |
| 2 | T-12.1.2 / S-12.1 | Run `python tools/contact_sheet.py` and open `contact_sheet.png` at 100% zoom. | You can read the rank and suit of all 52 faces, and the back is clearly a back. |
| 3 | E-04 | On your own desktop (Python 3.15): `pip install -r requirements.txt`, then `python -m durak_ui`. Play one quick-play game and one run encounter with the mouse. | The game plays from the menu to the game-over screen without errors. |

## Real-desktop behaviour (not reachable with the test driver)

| # | What | Pass when |
|---|---|---|
| 4 | Close the window with the OS close button, mid-game and on the menu. | The app exits cleanly (no error in the terminal). |
| 5 | Drag the window larger and smaller (it stops at 800×600). | Cards, seats, deck and buttons rearrange with nothing cut off or overlapping. |
| 6 | If you have a high-DPI / scaled display, check text and card sharpness. | Readable; note anything blurry. |
| 7 | Hot-seat with real people: Quick play → All human → Start, pass the device around. | Each player only ever sees their own hand; the "Pass the device to ..." screen appears every time control changes hands. |
| 8 | Feel of the AI pacing (`AI_DELAY` in `durak_ui/config.py`, 0 to 2.0 s, default 0.6). | Comfortable to follow; change the value if not. |

## Good to know while testing

- **Controls:** click cards to select them (several at once for attacks and transfers), then click the
  table to attack / add / pass the attack on, or click an attack card to beat it with the one selected
  card. Buttons: **Take**, **Reveal** (show a trump of the rank to pass the attack on), **Pass**
  (decline to add cards). **Esc** pauses.
- **Why was my click refused?** The reason appears above your hand, with the rule code (for example
  `DOES_NOT_BEAT`).
- **Pictures for review:** `python tools/screenshots.py` saves table screenshots at 2, 4, 6 and 8 players.
- **Card art:** placeholder art is drawn in code (OQ-08 still open). To use real images, set
  `CARD_IMAGE_FOLDER` in `durak_ui/config.py` to a folder with `2S.png` … `AC.png` and `back.png`.
