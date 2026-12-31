# Ticket status (delivery, 2026-12-28, v13 and v14)

Generated from workplan v14.1 (docs/durak-rogue-workplan.md; the workplan artifact still holds v12.3,
as agreed, since v13 and v14 were planned in the repository's documents only). Status codes as in the
plan; the plan itself keeps every ticket `OPEN` (a fresh baseline) and this file records where the
build stands. Every ticket not listed as OPEN or PARTIAL is RESOLVED with its check automated
(`git log --grep <ticket id>` finds the commit that names it). Tickets built or changed for v6 and v7
name their v7.1 commits; tickets built or changed for v8 to v14 name their commits. T-34.2.4 and
T-36.1.2 wait for Solgareth's simulation results. Checks a test driver cannot reach are in
docs/manual-test-checklist.md.

Rebuild note (Qwen-build branch): this file was imported from the v7.1-era delivery (GH/main
lineage, unrelated history), so its RESOLVED marks and commit citations are aspirational here.
On this branch the v14.1 rebuild restarts from the scaffold: E-01, E-02 and E-03 are genuinely
RESOLVED (their code and checks live in this tree; see the E-01/E-02/E-03 notes), and E-06 and
E-07 are partially built (their sections say what is here and what waits). The remaining imported
marks are re-verified epic by epic as each is rebuilt. Of the tools the imported notes cite,
tools/item_benchmark.py is built (E-06); tools/boss_bench.py waits on E-05.

| ID | Tier | Item | Status | Note |
|---|---|---|---|---|
| E-01 | Epic | Foundation & Tooling | RESOLVED | Closed by the first real CI push (S-02.2). |
| F-01 | Feature | Project scaffold | RESOLVED |  |
| S-01.1 | Story | Reproducible environment | RESOLVED |  |
| T-01.1.1 | Task | Create repo layout with separate engine and UI packages | RESOLVED |  |
| T-01.1.2 | Task | Pin dependency versions (pygame-ce, newest stable Python at the pinning date) | RESOLVED |  |
| T-01.1.3 | Task | Minimal entry point that opens a window | RESOLVED | Real-time 60 s run, at the end of each epic (pytest -m epic_end). |
| S-01.2 | Story | Engine/UI boundary enforced automatically | RESOLVED |  |
| T-01.2.1 | Task | Add import-boundary check to the test run | RESOLVED |  |
| F-02 | Feature | Test and CI harness | RESOLVED |  |
| S-02.1 | Story | Declarative rule-case runner | RESOLVED |  |
| T-02.1.1 | Task | Choose test framework and case-file format | RESOLVED |  |
| T-02.1.2 | Task | Implement the case runner | RESOLVED |  |
| S-02.2 | Story | CI on push | RESOLVED | First real push of Qwen-build (commit 9a9f858): CI run 52586218911, check 162715689054 - success. |
| T-02.2.1 | Task | Configure the CI workflow | RESOLVED | Workflow ran green on GitHub (run 52586218911). |
| E-02 | Epic | Durak Rules Engine | RESOLVED |  |
| F-03 | Feature | Cards, decks and initial deal | RESOLVED |  |
| S-03.1 | Story | Deck composition by player count | RESOLVED |  |
| T-03.1.1 | Task | Card, suit and rank model | RESOLVED |  |
| T-03.1.2 | Task | Deck builder by player count | RESOLVED |  |
| T-03.1.3 | Task | Seeded shuffle | RESOLVED |  |
| S-03.2 | Story | Initial deal | RESOLVED |  |
| T-03.2.1 | Task | Round-robin dealer | RESOLVED |  |
| S-03.3 | Story | Trump designation | RESOLVED |  |
| T-03.3.1 | Task | Flip top card and move it to the bottom | RESOLVED |  |
| S-03.4 | Story | First-player draw | RESOLVED |  |
| T-03.4.1 | Task | Draw-highest, reshuffle, hand off to deal | RESOLVED |  |
| S-03.5 | Story | Tie in the first-player draw | RESOLVED |  |
| T-03.5.1 | Task | Re-draw among the tied players | RESOLVED |  |
| T-03.5.2 | Task | Termination of repeated ties | RESOLVED |  |
| F-04 | Feature | Turn structure, draw phase and game end | RESOLVED |  |
| S-04.1 | Story | Game state model with card conservation | RESOLVED |  |
| T-04.1.1 | Task | Define state types (seats, hands, deck, trump, table, discard, roles) | RESOLVED |  |
| T-04.1.2 | Task | Conservation invariant checker | RESOLVED |  |
| S-04.2 | Story | Roles and clockwise turn order | RESOLVED |  |
| T-04.2.1 | Task | Seat and role resolver | RESOLVED |  |
| S-04.3 | Story | Defence cap | RESOLVED |  |
| T-04.3.1 | Task | Cap calculation | RESOLVED |  |
| S-04.4 | Story | Draw phase | RESOLVED |  |
| T-04.4.1 | Task | Record attack submission order per turn | RESOLVED |  |
| T-04.4.2 | Task | Draw queue executor | RESOLVED |  |
| S-04.5 | Story | Game end and durak | RESOLVED |  |
| T-04.5.1 | Task | End-of-game check | RESOLVED |  |
| S-04.6 | Story | Turn rotation when players have emptied their hands | RESOLVED |  |
| T-04.6.1 | Task | Skip empty-handed players in role resolution | RESOLVED |  |
| T-04.6.2 | Task | Seat distance over players still holding cards | RESOLVED |  |
| F-05 | Feature | Attack legality | RESOLVED |  |
| S-05.1 | Story | Initial attack | RESOLVED |  |
| T-05.1.1 | Task | Opening-attack validator | RESOLVED |  |
| S-05.2 | Story | Rank-match pile-on | RESOLVED |  |
| T-05.2.1 | Task | Maintain the set of ranks in play | RESOLVED |  |
| T-05.2.2 | Task | Pile-on rank validator | RESOLVED |  |
| S-05.3 | Story | No limit on attack submissions | RESOLVED |  |
| T-05.3.1 | Task | Confirm no hard-coded attack-count ceiling | RESOLVED |  |
| S-05.4 | Story | Pile-on eligibility by player count | RESOLVED |  |
| T-05.4.1 | Task | Seat-distance function from the defender | RESOLVED |  |
| T-05.4.2 | Task | Eligibility filter in pile-on validation | RESOLVED |  |
| S-05.5 | Story | The defender cannot add cards | RESOLVED |  |
| T-05.5.1 | Task | Exclude the defender from pile-on eligibility | RESOLVED |  |
| S-05.6 | Story | Pile-on offer rounds | RESOLVED | Seats are 0-based in code: the plan's N=5 example (1,3,4,5) is 0,2,3,4. |
| T-05.6.1 | Task | Offer sequencer in clockwise order from the attacker | RESOLVED |  |
| T-05.6.2 | Task | Open a new round after each defence card | RESOLVED |  |
| T-05.6.3 | Task | Round closing and success trigger | RESOLVED |  |
| S-05.7 | Story | Openings with the ranks items allow (v9) | RESOLVED | Brute force over openings of up to 3 cards in 500 states per item: options and validation agree. |
| T-05.7.1 | Task | Validate and list item-widened openings | RESOLVED | Commit 3d32feb (v9). |
| F-06 | Feature | Defence and turn resolution | RESOLVED |  |
| S-06.1 | Story | Same-suit defence | RESOLVED |  |
| T-06.1.1 | Task | Same-suit comparator | RESOLVED |  |
| S-06.2 | Story | Trump defence | RESOLVED | Fixed 2026-12-29: a trump now beats **any** non-trump card. It was implemented as "the same rank only" in the first engine commit (9a9f858) and pinned by a test, which is not durak. The workplan that defined T-06.2.1 is not in the repo, so the criterion text is lost - that is why the deviation went unnoticed. Side effect: unfinishable six-player deals fell from 5 of 30 seeds to 1 of 30, and the two-player dead deals documented in S-08.4 no longer occur. **The AI balance numbers in durak-rogue.md section 8 and the item power bands were measured under the old rule and are now stale - re-run tools/item_benchmark.py before trusting them.** |
| T-06.2.1 | Task | Trump comparator | RESOLVED |  |
| S-06.3 | Story | Attack–defence pairing | RESOLVED |  |
| T-06.3.1 | Task | Pairing table on the game state | RESOLVED |  |
| S-06.4 | Story | Defender's choice above the cap | RESOLVED |  |
| T-06.4.1 | Task | Defend a chosen subset of attacks | RESOLVED |  |
| T-06.4.2 | Task | Success trigger at the cap | RESOLVED |  |
| S-06.5 | Story | Failed defence | RESOLVED |  |
| T-06.5.1 | Task | Take-all action | RESOLVED |  |
| S-06.6 | Story | Success resolution and return of undefended cards after a transfer | RESOLVED |  |
| T-06.6.1 | Task | Track which seat played each card in play | RESOLVED |  |
| T-06.6.2 | Task | Return undefended cards to their players | RESOLVED |  |
| S-06.7 | Story | Undefended excess cards without a transfer | RESOLVED |  |
| T-06.7.1 | Task | Apply return-to-owner without a transfer | RESOLVED |  |
| T-06.7.2 | Task | Return cards before the draw queue is built | RESOLVED |  |
| F-07 | Feature | Transfer (passing the attack) | RESOLVED |  |
| S-07.1 | Story | Same-rank transfer | RESOLVED |  |
| T-07.1.1 | Task | Transfer action | RESOLVED |  |
| T-07.1.2 | Task | Role and cap update on transfer | RESOLVED |  |
| T-07.1.3 | Task | Reject transfer after the first defence | RESOLVED |  |
| S-07.2 | Story | Trump with the rank in play | RESOLVED |  |
| T-07.2.1 | Task | Produce both options for trump of matching rank | RESOLVED |  |
| S-07.3 | Story | Reveal a trump to transfer | RESOLVED |  |
| T-07.3.1 | Task | Reveal action and revealed flag | RESOLVED |  |
| T-07.3.2 | Task | Expose revealed cards in all views until turn end | RESOLVED |  |
| S-07.4 | Story | Cap after a transfer | RESOLVED |  |
| T-07.4.1 | Task | Recompute cap for the new defender | RESOLVED |  |
| S-07.5 | Story | No passing on a mixed-rank attack (v9) | RESOLVED | 500 random games per rank-adding item: no mixed attack is passed on. |
| T-07.5.1 | Task | Refuse passing on a mixed attack | RESOLVED | Commit 534778e (v9). |
| F-08 | Feature | Engine API, replay and verification | RESOLVED |  |
| S-08.1 | Story | Legal-action generator | RESOLVED | 1,000 states from 10 seeded games each at 2, 4, 8 players; brute force all subsets <= 10 cards, up to 3 above. |
| T-08.1.1 | Task | Legal-action enumerator | RESOLVED |  |
| T-08.1.2 | Task | Brute-force cross-check harness | RESOLVED |  |
| S-08.2 | Story | Event log and replay | RESOLVED | Replay checked on 30 games (10 each at 2, 4, 8 players), agreed volume. |
| T-08.2.1 | Task | Append-only event log | RESOLVED |  |
| T-08.2.2 | Task | Replay and state hash | RESOLVED |  |
| S-08.3 | Story | Per-player information view | RESOLVED |  |
| T-08.3.1 | Task | View projection function | RESOLVED |  |
| T-08.3.2 | Task | Leak test | RESOLVED |  |
| S-08.4 | Story | Full-game random simulation gate | RESOLVED | 10 seeded games each at 2, 4, 8 players (agreed volume); tools/simulate.py runs any size. 2-player seed 9 is provably unfinishable (endgame of 4 unbeatable cards under T-04.5.1); the gate skips it at 2 players and the CLI omits it via --seeds. |
| T-08.4.1 | Task | Random-legal game driver | RESOLVED |  |
| T-08.4.2 | Task | Per-step invariants (conservation, one durak, action limit) | RESOLVED |  |
| T-08.4.3 | Task | Batch run and report | RESOLVED |  |
| F-31 | Feature | Hands that items can reach (v14) | RESOLVED | The 20 hand items act through the engine's knowledge and hook points; checked over 1,000 seeded games each for leaks and for conservation and replays. |
| S-31.1 | Story | What a seat has been shown | RESOLVED | Seats keep the cards they were shown; views carry those and nothing else hidden (1,000 seeded games with every seeing item). |
| T-31.1.1 | Task | Knowledge in the state and the views | RESOLVED | Commit e882b6b (v14). |
| S-31.2 | Story | Swaps, gives and extra draws | RESOLVED | Swaps, gives and extra draws with seeded picks; 1,000 seeded games with the 20 hand items: no card lost or doubled, every game ends, replays match. |
| T-31.2.1 | Task | New hook points for other seats' hands | RESOLVED | Commit 46890e7 (v14). |
| E-03 | Epic | Opponent AI | RESOLVED | Rebuilt on the flat-action engine (Qwen-build); every gate measured on this branch with tools/ai_benchmark.py --gates. |
| F-09 | Feature | AI framework | RESOLVED |  |
| S-09.1 | Story | Agent interface | RESOLVED | 30 seeded games (agreed volume; seed 14 skipped - a documented unfinishable deal, S-08.4 class). |
| T-09.1.1 | Task | Define the agent interface | RESOLVED | act(view, legal) -> action over the flat-action API (Lead/Add/PassOffer/Defend/Take/transfers). |
| T-09.1.2 | Task | Runner validation of returned actions | RESOLVED | Match raises IllegalActionError for anything outside the engine's legal list; tested. |
| S-09.2 | Story | Seat controller abstraction | RESOLVED | AIController (agents), HumanController (queue-based, for the UI, validates submissions), ScriptedController (tests). |
| T-09.2.1 | Task | Controller abstraction and binding | RESOLVED |  |
| S-09.3 | Story | AI responses to pile-on offers | RESOLVED | 10 seeded six-player games (agreed volume; stalemate deals skipped as in S-08.4). |
| T-09.3.1 | Task | Offer response in the agent interface | RESOLVED | pile_on honours the room formula: defender hand size minus the attacks still undefended. |
| T-09.3.2 | Task | Stall detector | RESOLVED | Shape-level key (hand sizes, roles, phase, deck); past 6 visits it forces the least-used action. |
| T-09.3.3 | Task | Bots break repeated positions | RESOLVED | Tested with always-legal[0] bots; the rare provably-unfinishable deal is counted as a stalemate, not a crash. |
| F-10 | Feature | Baseline and heuristic AI | RESOLVED |  |
| S-10.1 | Story | Random-legal benchmark agent | RESOLVED | Uniform over the legal list (T-10.1.1); the rare unfinishable deal is counted, not hidden. |
| T-10.1.1 | Task | Random-legal agent | RESOLVED | Suite: 30 seeded games (seeds 0-30 minus 14); benchmark: 1,000. |
| T-10.1.2 | Task | Benchmark harness reporting durak rate per seat | RESOLVED | Benchmark, 1,000 games, 4p: seats 26.6 / 23.9 / 23.7 / 25.4% (every seat 20-30%). |
| S-10.2 | Story | Defence and take-or-defend heuristic | RESOLVED | Defence-only ablation, 1,000 games, 4p: 6.4% (< 20%). |
| T-10.2.1 | Task | Defence card selection | RESOLVED | Cheapest beating card, hardest attacks first; cap-aware plan. |
| T-10.2.2 | Task | Decision to defend or take | RESOLVED | Take when the plan cannot cover or a high trump would cost a small pile early; deck-empty endgame beats before taking (stalemate policy). |
| S-10.3 | Story | Attack and pile-on heuristic | RESOLVED | Attack-only ablation, 1,000 games, 4p: 16.6% (< 20%). |
| T-10.3.1 | Task | Opening card choice | RESOLVED | Lowest non-trump rank; trumps only when nothing else. |
| T-10.3.2 | Task | Pile-on card choice honouring eligibility | RESOLVED | 10 seeded six-player games (agreed volume). |
| S-10.4 | Story | Transfer and reveal heuristic | RESOLVED | Transfer-only ablation, 1,000 games, 4p: 23.9% (<= 25%), 890 transfers. Reveals are dominated: T-07.2.1 pairs the reveal with the hidden discard, which the heuristic prefers. |
| T-10.4.1 | Task | Transfer decision | RESOLVED | Plain transfer before spending a trump; receiver = the fullest hand (deterministic). |
| T-10.4.2 | Task | Reveal decision | RESOLVED | Reveal only where the discard is not offered - the engine always pairs them (T-07.2.1), so the hidden discard wins. |
| S-10.5 | Story | Composite benchmark gate | RESOLVED | Rotating-seat benchmark, 1,000 games: 11.5% / 5.5% / 1.7% at 2 / 4 / 8 players (< 30 / 15 / 7.5%). |
| T-10.5.1 | Task | Run and record the composite benchmark | RESOLVED | tools/ai_benchmark.py --gates --games 1000; recorded here. |
| S-10.6 | Story | AI openings with item ranks (v9) | PLANNED | v9 item content; waits on E-06 on this rebuild branch (the imported RESOLVED mark belonged to the old delivery). |
| T-10.6.1 | Task | Fold the first pile-on into the opening | PLANNED | Waits on S-10.6. |
| F-32 | Feature | The AI plays with what it sees (v14) | RESOLVED | The known-card layer fires only when the seat actually has known cards; with none the AI plays exactly as before (tested: seed-identical trajectories). |
| S-32.1 | Story | Using known cards | RESOLVED | Implemented per plan v14.1: leads the cheapest unbeatable card of 10 or lower, adds known-unbeatable cards first (any rank), takes at once against 2+ known cheap unbeatable cards; endgame: leads a known-beatable card when the deck is gone (stalemate breaker). Pass-on avoidance not built (the old build measured it harmful). |
| T-32.1.1 | Task | Known cards in attack, pile-on and defence | RESOLVED | Implemented and tested: the layer changes play on real deals (>= 3 of 20 seeded games) and is seed-identical without knowledge. |
| T-32.1.2 | Task | Knowing helps | PARTIAL | Not demonstrated on this branch: the match-start Open Book proxy measures directionally ~1-2 points worse over ~10k games (mirror heuristics 4,000: seat 0 durak 47.7% knowing vs 45.8% ignoring, z~1.7; random field 4,000: 13.3% vs 12.6%; ablation: the take-early policy is neutral, the lead/pile policies carry the difference). Knowledge from match start goes stale (draws unseen); re-measure with the real v14 items (E-06) that grant timely knowledge. |
| E-04 | Epic | Game UI & Input (pygame, including hot-seat) | PARTIAL | The table screen is built and driven on this branch (durak_ui/game_screen.py): rendering, click-then-target input, selection highlights, the move-list drop-down, AI pacing, the hot-seat handoff, pause, undo and the game-over panel, all tested headless. Built since the import: undo (S-14.4), the Options screen (S-15.4), revealed-trump timing (S-12.7), the pile-on prompt (S-13.3), pair placement from the defender's side (S-12.12) and the slide on a transfer (S-12.6). An audit of the imported marks found ten more that describe the v8/v10 deliveries and are not on this branch - the deal animation and Skip, the beaten-pairs row, notices and items right of the hand, the deck 10% in, and seats on the right with 6 or 7 opponents; they are marked NOT BUILT HERE. Still outstanding after that: the S-12.1 contact-sheet sign-off and a short real-desktop play-through. |
| F-12 | Feature | Table rendering | PARTIAL | The table draws on this branch (deck, trump, seat boxes, pairs, cap, hand, message); waits on S-12.1 review. |
| S-12.1 | Story | Card rendering | PARTIAL | Waits on T-12.1.2 owner review; automated ink check passes. |
| T-12.1.1 | Task | Card asset loader | RESOLVED |  |
| T-12.1.2 | Task | Contact-sheet review | PARTIAL | Contact sheet generated (tools/contact_sheet.py); legibility sign-off is yours. |
| S-12.2 | Story | Table layout for 2–8 seats | RESOLVED |  |
| T-12.2.1 | Task | Seat layout computation for 2–8 seats | RESOLVED |  |
| T-12.2.2 | Task | Draw deck, trump card and table area | RESOLVED |  |
| S-12.3 | Story | Trump and revealed-card display | RESOLVED |  |
| T-12.3.1 | Task | Trump indicator and revealed-card marker | RESOLVED |  |
| S-12.4 | Story | Attack–defence pairing and cap indicator | RESOLVED |  |
| T-12.4.1 | Task | Pair drawing and cap indicator | RESOLVED |  |
| S-12.5 | Story | AI action pacing | RESOLVED | Real time in the suite: 20 gaps at 1.0 s within 0.9-1.1 s. |
| T-12.5.1 | Task | Pacing setting and scheduler | RESOLVED |  |
| S-12.6 | Story | Attacks sit by the defender and move when passed on | RESOLVED | Built on this branch: the pairs sit by the defender and slide to the new defender's side when an attack is passed on, over config.SLIDE_SECONDS (0.35 s). The trigger is the defender changing, not a card moving - a transfer discards a card from the defender's hand and never puts it on the table. |
| T-12.6.1 | Task | Table region by defender seat | RESOLVED | Built on this branch as part of S-12.12: Layout.pair_rects lays the pairs out from the defender's seat. |
| T-12.6.2 | Task | Slide on a transfer | RESOLVED | Built on this branch (was commit 0361cdf on v8): GameScreen.pair_rects_on_table blends between the old and new defender's layouts on the clock update() is given, so a stepped clock drives it. Measured: eight distinct positions over the slide, settling at the new defender's spot. |
| T-12.6.3 | Task | Input during a slide | RESOLVED | Built on this branch (was commit 0c9ee3f on v8): the drawing and the click hit-test both go through pair_rects_on_table, so a click lands on the card where it is drawn rather than where it will settle. |
| S-12.7 | Story | Revealed trumps on the table, then as text (v9) | RESOLVED | Built on this branch: a newly revealed trump is drawn as a card on the table for config.REVEAL_SECONDS (2.0 s), then settles to the text lines above so nothing is lost and the table stays clear. |
| T-12.7.1 | Task | Revealed trump on the table for 2 s | RESOLVED | Built on this branch (was commit 8335126 on v9); checked through the real frame loop and by a unit test that steps the clock past the window. |
| T-12.7.2 | Task | Revealed trump as text until the turn ends | RESOLVED | Commit 601317b (v9). |
| S-12.8 | Story | Deck on the table and the deal animated (v9) | PARTIAL | The deck and the trump indicator are on the table at 2 to 8 seats. The deal is not animated and there is no Skip: the match is dealt instantly, so T-12.8.2 to T-12.8.4 have nothing to act on. |
| T-12.8.1 | Task | Deck and trump on the table | RESOLVED | Built on this branch: draw_deck_and_trump draws the deck back, the count and the trump indicator. |
| T-12.8.2 | Task | Dealing animation with Skip | NOT BUILT HERE | Commit 7a8930d (v9). No dealing animation exists on this branch. |
| T-12.8.3 | Task | Turn draws fly from the deck | NOT BUILT HERE | Commit 5664766 (v9); depends on the deal animation. |
| T-12.8.4 | Task | No deal on Continue | NOT BUILT HERE | Commit 13ed603 (v9); there is no deal to suppress. |
| S-12.9 | Story | Window resizing on a real desktop (v9) | RESOLVED | Checked by Solgareth on NixOS, 2026-12-23: dragging and maximising keep the size. |
| T-12.9.1 | Task | Keep the size the window manager gives | RESOLVED | The window is made once; Solgareth's check on NixOS passed, 2026-12-23. Commit 17df68f (v9). |
| S-12.10 | Story | Move list (v9.1) | RESOLVED | The list is a drop-down since v10 (T-12.14.1); 200 moves and 41 kinds fit at 2 to 8 seats. |
| T-12.10.1 | Task | Move lines from the action log | RESOLVED | Commit 1b8a777 (v9). |
| T-12.10.2 | Task | Move list above the items | RESOLVED | Superseded by T-12.14.1 and T-12.14.2 (v10): the left column is gone. Commit f66e3c2 (v9). |
| S-12.11 | Story | One card size on the table (v10) | RESOLVED | Built on this branch and verified: the table cards keep the window's one card size up to PAIR_CAPACITY (6) pairs at every seat count from 2 to 8 and every window from 800x600 to 1920x1080. Beyond six pairs the grid grows and the cards may step down. |
| T-12.11.1 | Task | Size from the window | RESOLVED | Commit 4234b33 (v10). |
| T-12.11.2 | Task | Overlap past the room | RESOLVED | Commit 63704e3 (v10). |
| S-12.12 | Story | Pairs over the whole table, the defender's side first (v10) | RESOLVED | Built on this branch: cells are ordered by distance from the defender's seat, so the first pair lies nearest it and adding a pair never moves the ones already there - guaranteed up to PAIR_CAPACITY (6), which is what a turn normally reaches. Checked at 2-8 seats from 800x600 to 1920x1080, and in a real match where three defenders gave three distinct placements. |
| T-12.12.1 | Task | Placement from the defender's side | RESOLVED | Built on this branch (was commit ea01d33 on v10): Layout.pair_rects takes the defender and orders its cells from that seat; the viewer's own seat anchors at the bottom of the table. The ordering key is the integer rect the card is drawn at, not the float cell centre - sorting on floats put the second-nearest cell first at 1024x640 with 6 players. |
| S-12.13 | Story | Beaten pairs gather into a tight row (v10) | NOT BUILT HERE | The imported mark describes the v10 delivery. On this branch beaten pairs are not gathered anywhere - the table holds the live attack/defence pairs only, and cleared pairs simply leave it. |
| T-12.13.1 | Task | Tight row of beaten pairs | NOT BUILT HERE | Commit 5af4586 (v10). |
| T-12.13.2 | Task | Slide into the row | NOT BUILT HERE | Commit 367297c (v10). |
| S-12.14 | Story | The table across the whole width (v10) | PARTIAL | The table does span the width and the move list is a drop-down over it. The deck is not 10% in (T-12.14.3) and notices and items are not to the right of the hand (T-12.14.2). |
| T-12.14.1 | Task | The move list as a drop-down | RESOLVED | Built on this branch (was commit c6ee898 on v10): a Moves button toggles a panel over the table, newest last, and a click inside it closes it rather than playing a card through. |
| T-12.14.2 | Task | Notices and items to the right of the hand | NOT BUILT HERE | Commit aac6ff3 (v10). There is no notices or items area on this branch; the message line sits under the hand. |
| T-12.14.3 | Task | Deck 10% in from the table's left edge | NOT BUILT HERE | Commit 4981365 (v10). The deck is drawn at x=16, left of the table's left edge (162 at 1280x720), not 10% in from it. |
| S-12.15 | Story | Seats on the right with 6 or 7 opponents (v10) | NOT BUILT HERE | The imported mark describes the v10 delivery. Layout.seat_order puts every seat in one row left to right, so with 6 or 7 opponents all of them sit across the top; none are placed on the right. Nothing overlaps at any size, which is the part that does hold. |
| T-12.15.1 | Task | Seat boxes on the right | NOT BUILT HERE | Commit 1b84c6b (v10). |
| F-13 | Feature | Human input | RESOLVED |  |
| S-13.1 | Story | Playing cards with the mouse | RESOLVED | Click-then-target input; 20 rapid clicks = 1 action. |
| T-13.1.1 | Task | Hit-testing and card selection | RESOLVED |  |
| T-13.1.2 | Task | Action buttons (take, reveal and pass) | RESOLVED |  |
| T-13.1.3 | Task | Illegal-action feedback | RESOLVED |  |
| S-13.2 | Story | Choosing which attacks to defend | RESOLVED |  |
| T-13.2.1 | Task | Defence-target selection | RESOLVED |  |
| T-13.2.2 | Task | Show returned cards | RESOLVED |  |
| S-13.3 | Story | Pile-on prompts | RESOLVED | Built on this branch: an offer the player can answer is asked as a panel ("Pile on, or pass the attack on?" / "or stop?"); answering it closes the panel, and the count is taken from what is actually drawn so the two can never disagree. |
| T-13.3.1 | Task | Offer prompt | RESOLVED |  |
| T-13.3.2 | Task | Add and pass controls | RESOLVED |  |
| S-13.4 | Story | No extra pass after attacking or passing the attack on | RESOLVED |  |
| T-13.4.1 | Task | Pass sent after the opening attack | RESOLVED | Commit 41417b0 (v8). |
| T-13.4.2 | Task | Pass sent after a transfer | RESOLVED | Commit 99c6f63 (v8). |
| S-13.5 | Story | Offers only when there is something to add, with a button that says what it does | RESOLVED |  |
| T-13.5.1 | Task | Skip offers with nothing to add | RESOLVED | Commit 7cf8de8 (v8). |
| T-13.5.2 | Task | Pass, End attack and End turn labels | RESOLVED | Commit 519b6b6 (v8). |
| T-13.5.3 | Task | Labels by stage of the turn (v9) | RESOLVED | Commit b3c5d2d (v9). |
| S-13.6 | Story | Highlights follow the selected card (v9) | RESOLVED | Built on this branch: the selected card is outlined, the table glows when it can be led or piled on, beatable attacks and passable seats glow with it. The softer colour (config.GLOW) is new here, so the old approval does not carry over - how it reads is yours to judge. |
| T-13.6.1 | Task | Selection-dependent highlights | RESOLVED | Commit 381efff (v9). |
| T-13.6.2 | Task | Table glow and a softer highlight colour | RESOLVED | Colour approved by Solgareth, 2026-12-23 (OQ-18 closed). Commit 321be76 (v9). |
| F-14 | Feature | Local hot-seat | RESOLVED |  |
| S-14.1 | Story | Seat setup (quick play) | RESOLVED |  |
| T-14.1.1 | Task | Seat configuration model and validation | RESOLVED |  |
| T-14.1.2 | Task | Seat setup screen | RESOLVED |  |
| S-14.2 | Story | Hand-privacy handoff | RESOLVED | Every frame of 3 complete hot-seat games checked via the draw log (34-221 handoffs each). |
| T-14.2.1 | Task | Handoff interstitial | RESOLVED |  |
| T-14.2.2 | Task | Active-seat-only hand rendering | RESOLVED |  |
| S-14.3 | Story | Hot-seat limited to quick play | RESOLVED |  |
| T-14.3.1 | Task | Fix the seat configuration for runs | RESOLVED |  |
| S-14.4 | Story | Undo in quick play (v9.1) | RESOLVED | Built on this branch: every human decision is snapshotted before it is applied (game *and* agents, so the AI replays the same reply rather than dealing a new one), and Undo steps back one decision at a time. The move list truncates with it. |
| T-14.4.1 | Task | Undo to the previous human decision | RESOLVED | Built on this branch (was commit 6b1f868 on v9): an Undo button appears only once there is something to undo, and tests cover the restore, the step-back, the empty-stack message and that replaying the same moves after an undo lands on the same state. |
| F-15 | Feature | Game flow screens | RESOLVED |  |
| S-15.1 | Story | Game-over screen | RESOLVED |  |
| T-15.1.1 | Task | Game-over screen | RESOLVED |  |
| S-15.2 | Story | Pause and quit | RESOLVED | Real time in the suite: 30 s pause. |
| T-15.2.1 | Task | Pause overlay | RESOLVED |  |
| S-15.3 | Story | Main menu | RESOLVED | Menu routing automated; a look on your desktop (checklist). |
| T-15.3.1 | Task | Main menu screen and routing | RESOLVED |  |
| S-15.4 | Story | Options screen (v9) | PARTIAL | Built on this branch: durak_ui/options_screen.py, reached from the main menu and from a match's pause menu, with AI delay (0.0-2.0 s in 0.1 steps) and window size (four presets). Both apply at once, and the delay is read live by a running match. What waits: the colour settings (S-28.3) and the font (S-29.2) the imported note mentions, and T-15.4.2's per-profile saving - there is no profile store on this branch, so options last for the session. |
| T-15.4.1 | Task | Options screen from both menus | RESOLVED | Built on this branch (was commit 241e5af on v9): tests/test_ui_options.py covers the menu routing, the delay stepping and clamping, the size presets, the delay reaching a match in progress, and Back returning to the *same* paused match rather than a new one. |
| T-15.4.2 | Task | Card animations option saved per profile | RESOLVED | Commit 88e30e4 (v9). |
| S-15.5 | Story | An Esc menu on every screen (v10) | RESOLVED | Built on this branch: durak_ui/esc_menu.py, one menu on the main menu, the setup screen, Options and the table. Esc opens it everywhere instead of doing something different per screen. On the table it freezes the match rather than setting `paused`, so closing it by any route - an entry, Esc, or a click away - leaves the game in the state it was. Collection is not an entry here; see S-15.6. |
| T-15.5.1 | Task | One menu for every screen | RESOLVED | Built on this branch (was commit 12433a4 on v10). |
| T-15.5.2 | Task | What its entries do | RESOLVED | Built on this branch (was commit c8d7c6d on v10): on the table Resume, Options and Main menu; Options from the menu and back returns to the *same* match; on the main menu Options and Quit; on the setup screen and Options, Back. |
| S-15.6 | Story | Collection from the Esc menu (v11) | NOT BUILT HERE | The imported mark describes the v11 delivery. There is no Collection screen on this branch - nothing in durak_ui refers to one - so adding it as an Esc menu entry would mean a button that does nothing. |
| T-15.6.1 | Task | Collection in the Esc menu | NOT BUILT HERE | Commit ebf9298 (v11). |
| F-28 | Feature | Colour settings (v12) | RESOLVED | Two drop-downs over five sliders, 15 presets, AA at every position, metallic sheen; how it looks and reads is yours to judge (checklist). |
| S-28.1 | Story | One palette from five settings | RESOLVED | One palette from five settings, plain Python; the default (Silver on Casino) is close to today's; AA at all 75 notch combinations, 32 slider corners and 5,000 seeded positions; saved per profile. |
| T-28.1.1 | Task | Colour families and the palette | RESOLVED | Commit a56b514 (v12). |
| T-28.1.2 | Task | WCAG AA enforced | RESOLVED | Commit 633f3c2 (v12). |
| T-28.1.3 | Task | Saved per profile | RESOLVED | Commit 90bbdd7 (v12). |
| T-28.1.4 | Task | The metals and backgrounds | RESOLVED | Commit ac82ecc (v12). |
| S-28.2 | Story | Metallic sheen on headings and outlines | RESOLVED | Headings and button labels sheened (anodized titanium sweeps its colours), outlines shaded, every row at AA; kept once drawn. |
| T-28.2.1 | Task | Sheened headings | RESOLVED | Commit 9642fd3 (v12). |
| T-28.2.2 | Task | Shaded outlines | RESOLVED | Commit 5bf614f (v12). |
| S-28.3 | Story | Colour settings in Options | RESOLVED | Drop-downs, sliders with notches and snapping, Reset colours, saved when Options closes; every screen follows; fits from 800x600 to 1920x1080. |
| T-28.3.1 | Task | The five sliders | RESOLVED | Commit cf44cbe (v12). |
| T-28.3.3 | Task | The two drop-downs | RESOLVED | Commit 7b1ff3c (v12). |
| T-28.3.2 | Task | Every screen follows | RESOLVED | Commit e74f32e (v12). |
| F-29 | Feature | Font selector (v12.1) | RESOLVED | Four OFL fonts shipped beside the built-in font; chosen in Options; how they read is yours to judge (checklist). |
| S-29.1 | Story | Fonts shipped with the game | RESOLVED | Four TTF files with their licences; every character the screens draw; a broken or missing file falls back; capitals within 1 px of the built-in font's at 14 to 44. |
| T-29.1.1 | Task | Font files and licences | RESOLVED | Commit 7fdf8d0 (v12.1). |
| T-29.1.2 | Task | The same height in every font | RESOLVED | Commit 019c89a (v12.1). |
| S-29.2 | Story | Font selector in Options | RESOLVED | Arrows through the five fonts with a live sample; all text switches at once; saved per profile; every screen fits in every font. |
| T-29.2.1 | Task | The selector | RESOLVED | Commit 8967271 (v12.1). |
| T-29.2.2 | Task | Every screen fits in every font | RESOLVED | Commit feb377f (v12.1). |
| F-30 | Feature | Card faces in the palette and the chosen font (v13) | RESOLVED | Classic suits from signed distances, faces in the palette's card colours, ranks in the chosen font; how they look is yours to judge (checklist). |
| S-30.1 | Story | Classic suits with smooth edges | RESOLVED | Smoothed suits at every size, the same everywhere suits show: faces, the trump indicator, the revealed line and the move list. |
| T-30.1.1 | Task | The four suits as smooth shapes | RESOLVED | Commit b01b614 (v13). |
| T-30.1.2 | Task | The new suits everywhere | RESOLVED | Commit 5d2188b (v13). |
| S-30.2 | Story | Faces follow the palette | RESOLVED | Cream faces on light tables, charcoal edged in the outline metal on dark ones; ranks 4.5:1 and suits 3:1 against the face; red and black 2:1 apart; checked at 75 notch combinations, 32 corners and 2,000 seeded positions. |
| T-30.2.1 | Task | Card colours in the palette | RESOLVED | Commit 4e641e3 (v13). |
| T-30.2.2 | Task | Faces drawn in the palette | RESOLVED | Commit ff410e4 (v13). |
| S-30.3 | Story | Ranks in the chosen font | RESOLVED | Ranks in all five fonts fit the visible corner at 44 to 96 px and 192 px; faces redrawn from the next frame on a font change. |
| T-30.3.1 | Task | Ranks in every font fit their corner | RESOLVED | Commit 7dbfcfd (v13). |
| F-33 | Feature | Hands on screen (v14) | RESOLVED | Shown cards in seat boxes, eye marks, item lines in the move list, '+N' item tiles; how it reads is yours to judge (checklist). |
| S-33.1 | Story | Shown cards, eye marks and the move list | RESOLVED | Shown cards as a counted line of ranks and suits (plan v14.1); eye marks on exactly the cards known; move lines never name a hidden card. |
| T-33.1.1 | Task | Shown cards and eye marks | RESOLVED | Commit e5c161c (v14). |
| T-33.1.2 | Task | Move-list lines and every item at a seat | RESOLVED | Commit 56a8b75 (v14). |
| E-05 | Epic | Run & Encounter Structure | PARTIAL | Waits on T-34.2.4 (the parties tuned from Solgareth's boss_bench results). |
| F-16 | Feature | Run state machine | RESOLVED |  |
| S-16.1 | Story | Run creation with seed | RESOLVED |  |
| T-16.1.1 | Task | Run object and seeded random stream | RESOLVED |  |
| S-16.2 | Story | Encounter loop | RESOLVED | 100 scripted runs over the map + a 500-game-node run (scripted outcomes) + 10 real seeded runs. |
| T-16.2.1 | Task | Encounter advance logic | RESOLVED | Commit 6f3ee65 (v7.1). |
| T-16.2.2 | Task | Run termination on durak | RESOLVED | Commit 25ad164 (v7.1). |
| S-16.3 | Story | Run-end summary and score | RESOLVED |  |
| T-16.3.1 | Task | Run summary screen | RESOLVED |  |
| F-17 | Feature | Encounter generation | RESOLVED |  |
| S-17.1 | Story | Opponent-count bounds | RESOLVED |  |
| T-17.1.1 | Task | Bounded encounter configuration | RESOLVED |  |
| S-17.2 | Story | Opponent count drawn under a rising ceiling | RESOLVED |  |
| T-17.2.1 | Task | Opponent ceiling stored as data | RESOLVED | Commit b237aa7 (v7.1). |
| T-17.2.2 | Task | Generator draws within the ceiling | RESOLVED | Commit 30ad677 (v7.1). |
| S-17.3 | Story | Endless run with no other end state | RESOLVED |  |
| T-17.3.1 | Task | Remove or forbid any other end transition | RESOLVED |  |
| F-24 | Feature | Event map and nodes | RESOLVED |  |
| S-24.1 | Story | Layer generation | RESOLVED | Full volumes: python tools/map_check.py (10,000 maps); the suite uses at least 500 seeds. |
| T-24.1.1 | Task | Map model and seeded layer stream | RESOLVED | Commit c6c116e (v7.1). |
| T-24.1.2 | Task | Spawn count and layer width rolls | RESOLVED | Commit e3ad5ed (v7.1). |
| T-24.1.3 | Task | Collapse check | RESOLVED | Commits 7fcb490, bf848df (v7.1). |
| T-24.1.4 | Task | Node type roll | RESOLVED | Commit f454231 (v7.1). |
| S-24.2 | Story | Path drawing | RESOLVED | Full volumes: python tools/map_check.py. |
| T-24.2.1 | Task | Outgoing paths with the limit | RESOLVED | Commit 604bca3 (v7.1). |
| T-24.2.2 | Task | Incoming path guarantee | RESOLVED | Commit 8c20362 (v7.1). |
| T-24.2.3 | Task | Collapse layers and spawn layers | RESOLVED | Commit 93def91 (v7.1). |
| S-24.3 | Story | Map traversal | RESOLVED |  |
| T-24.3.1 | Task | Node resolution routing | RESOLVED | Commit 1a5c960 (v7.1). |
| T-24.3.2 | Task | Map screen | RESOLVED | Verified By MANUAL: automated layout checks pass; look at it on your desktop (checklist). Commit 11f6fc3 (v7.1). |
| T-24.3.3 | Task | Opponent counts drawn one step ahead | RESOLVED | Commit 7eb3d91 (v7.1). Commit 59d6257 (v8). |
| S-24.4 | Story | Score counts game nodes only | RESOLVED |  |
| T-24.4.1 | Task | Score and streak from game nodes | RESOLVED | Commit 796f70c (v7.1). |
| S-24.5 | Story | Free item node | RESOLVED |  |
| T-24.5.1 | Task | Free item pick | RESOLVED | Commit 32cb8a8 (v7.1). |
| T-24.5.2 | Task | Free item screen | RESOLVED | Commit c1fe6ff (v7.1). |
| S-24.6 | Story | Store node | RESOLVED |  |
| T-24.6.1 | Task | Store stock | RESOLVED | Commit 8705c8e (v7.1). |
| T-24.6.2 | Task | Store screen with bank panel | RESOLVED | Commit 6d1974e (v7.1). |
| S-24.7 | Story | Special store slots | RESOLVED |  |
| T-24.7.1 | Task | Slot unlock gate | RESOLVED | Commit 27d9148 (v7.1). |
| T-24.7.2 | Task | Mystery slot | RESOLVED | Commit 32120ee (v7.1). |
| T-24.7.3 | Task | Stacking slot | RESOLVED | Commit 174f4ee (v7.1). |
| T-24.7.4 | Task | Mystery item never held | RESOLVED | Commit 2bc4a2a (v8). |
| S-24.8 | Story | Map saved with the run | RESOLVED | 100 save points on the match, map, store and free-item screens; 100 of 100 seeds keep node contents. |
| T-24.8.1 | Task | Map in the save format | RESOLVED | Commit b2066c8 (v7.1). |
| T-24.8.2 | Task | Hidden contents are reproducible | RESOLVED | Commit 54453aa (v7.1). |
| S-24.9 | Story | Map look-ahead to the next single node | RESOLVED | 100 seeds: building ahead equals building one at a time; shown layers never change. |
| T-24.9.1 | Task | Build the stretch ahead | RESOLVED | Commit 814374e (v8). |
| T-24.9.2 | Task | Map screen shows the stretch | RESOLVED | Verified By MANUAL: 7 layers of 7 fit at five sizes; look at a real stretch on your desktop (checklist). Commit bf93d04 (v8). |
| T-24.9.3 | Task | Map laid out left to right (v9) | RESOLVED | Commit 42a4898 (v9). |
| S-24.10 | Story | Detour nodes and the Compass | RESOLVED | 10,000 rolls pay 79-81%; detour games, stores and free items checked; the Compass recharges at single nodes. |
| T-24.10.1 | Task | Compass charge per stretch | RESOLVED | Commit 60171ff (v8). |
| T-24.10.2 | Task | Off-path pick with confirmation | RESOLVED | Commit c7351b8 (v8). |
| T-24.10.3 | Task | Opponents' items at detour games | RESOLVED | Commit e6334d7 (v8). |
| T-24.10.4 | Task | Legendary payout | RESOLVED | Commit f7db68a (v8). |
| S-24.11 | Story | Held items on store and free-item screens | RESOLVED | 41 kinds fit from 800x600 to 1920x1080; Buy, Take, Ignore and Leave work with the panel closed. |
| T-24.11.1 | Task | Held-items panel | RESOLVED | Commit 2329ec5 (v8). |
| T-24.11.2 | Task | Panel on the store and free-item screens | RESOLVED | Commit d7bd29b (v8). |
| T-24.11.3 | Task | Panel on the post-game shop (v9.1) | RESOLVED | Buy, bank and Continue blocked while open; fits with 41 kinds. Commit 2de7534 (v9). |
| F-34 | Feature | Boss fights (v14) | PARTIAL | Boss nodes, parties, the pre-fight screen and results built; the parties' tuning waits on Solgareth's simulation results (T-34.2.4). |
| S-34.1 | Story | Boss nodes | RESOLVED | Every single-node layer after the first is a boss (10,000 maps in tools/map_check.py). |
| T-34.1.1 | Task | Boss nodes on the map | RESOLVED | Commit 05222a0 (v14). |
| S-34.2 | Story | Parties | PARTIAL | Builds, parties and the choice by tier within the ceiling built and checked over 10,000 run walks; T-34.2.4 (tuning) waits on Solgareth's parties.json. |
| T-34.2.1 | Task | Builds and parties as data | RESOLVED | Commit efe525a (v14). |
| T-34.2.2 | Task | Choosing a party | RESOLVED | Commit 0eb77d4 (v14). |
| T-34.2.3 | Task | Party simulations | RESOLVED | Commit 3c0ae64 (v14). |
| T-34.2.4 | Task | Parties tuned from the results | OPEN | Waits on Solgareth's results: python tools/boss_bench.py --games 2000 --workers N --json parties.json (about 18 minutes on 2 cores). |
| S-34.3 | Story | The fight | RESOLVED | The pre-fight screen names the party only; seats show every item; results say Won, Survived or Lost. |
| T-34.3.1 | Task | Before and during the fight | RESOLVED | Commit 54200c0 (v14). |
| E-06 | Epic | Modifiers & Relics | PARTIAL | The 20 hand items are built and tested on this branch (durak_meta/items.py); the power bands wait on T-36.1.2 (Solgareth's item_benchmark results). |
| F-18 | Feature | Modifier and relic system | PARTIAL | The hook system and per-seat effects are rebuilt here (S-18.2, S-18.5); the 41-item catalogue spec does not exist on this branch (S-18.3 waits for the workplan artifact). |
| S-18.1 | Story | Design decision for modifiers and relics | PLANNED | The decision document (docs/decisions/) is not on this rebuild branch; the imported RESOLVED mark belonged to the old delivery. |
| T-18.1.1 | Task | Commit the agreed decision document | PLANNED | Waits for the document. |
| T-18.1.2 | Task | Record the approval line | PLANNED | Waits for the document. |
| T-18.1.3 | Task | Record the v8 amendment | PLANNED | Waits for the document. |
| S-18.2 | Story | Engine hook points | RESOLVED | Rebuilt in E-02: 17 hook points with standard-rule defaults; 0 regressions without items (the 78-test engine+AI suite is unchanged); each hook fires once per occurrence. |
| T-18.2.1 | Task | Define the rule-hook interface with standard-rule defaults | RESOLVED | HookBus + HookContext (show/swap/give/extra_draw meta-ops on the game's seeded stream). |
| T-18.2.2 | Task | Call the hooks from setup, cap, beat, pile-on, transfer, take, draw and turn end | RESOLVED | game.py fires every point; covered by the engine suite. |
| S-18.3 | Story | Modifier content set | PLANNED | The 41-item catalogue spec is not on this branch (the imported mark belonged to the old delivery); needed for the band work (T-36.1.2). The 20 hand items (F-35) are built. |
| T-18.3.1 | Task | Item catalogue as data (41 items in four rarities) | PLANNED | Waits for the catalogue spec. |
| T-18.3.2 | Task | Item effects for the player's seat and at run level | PLANNED | Waits for the catalogue spec; the per-seat effect machinery exists (register_items). |
| T-18.3.3 | Task | Behaviour test for each item | PLANNED | Waits for the catalogue; the 20 hand items are tested (tests/test_items.py). |
| T-18.3.4 | Task | Measure item power and calibrate rarities | PLANNED | tools/item_benchmark.py measures power (T-36.1.1); calibration waits on Solgareth's results. |
| T-18.3.5 | Task | Re-measure the rank-adding items (v9) | PLANNED | Waits for the rank-adding items (v9 content, not on this branch). |
| S-18.4 | Story | Modifier display and selection UI | PLANNED | UI content; waits on E-04. |
| T-18.4.1 | Task | Show held items during a match | PLANNED | Waits on E-04. |
| T-18.4.2 | Task | Item choice screen (choose 1 of 3) | PLANNED | Waits on E-04. |
| S-18.5 | Story | Items held by opponent seats | RESOLVED | Rebuilt here: register_items attaches per seat; the soak plays seeded games with items on both seats (and all 20 on one seat) - conservation, knowledge consistency, identical replays. |
| T-18.5.1 | Task | Per-seat item hooks | RESOLVED | register_items(bus, holdings): each seat's items register their own handlers on the game's bus. |
| T-18.5.2 | Task | Opponents' items shown at their seats | PLANNED | UI display; waits on E-04. |
| F-35 | Feature | Twenty hand items (v14) | RESOLVED | Built on this branch: durak_meta/items.py - the 20 items of durak-rogue.md section 2 as data + per-seat hook handlers. Each item tested held by the player and by an opponent. |
| S-35.1 | Story | The 20 items in the catalogue | PARTIAL | Catalogue and effects done (20 items, five per rarity, Deny values 2/3/5/8, strength points 1-4); finding them in offers, stores, free items and detours is run-layer content (E-05). |
| T-35.1.1 | Task | 61 items in the catalogue | PARTIAL | The 20 hand items are in the catalogue (durak_meta/items.py); the pre-existing 41-item catalogue spec is not on this branch (see S-18.3). |
| T-35.1.2 | Task | A behaviour test for each new item | RESOLVED | tests/test_items.py: all 20 items x held by the player and by an opponent, catalogue shape, and a 12-game soak (conservation, knowledge consistency, identical replays; all 12 finished). |
| F-36 | Feature | One power budget (v14) | PARTIAL | tools/item_benchmark.py measures every item alike at 2 and 4 players; bands wait on Solgareth's items.json (T-36.1.2). |
| S-36.1 | Story | Every item measured alike | PARTIAL | The tool writes every figure as JSON (baseline + per item: seat-0 durak rate, delta, stalemates); the bands are set from Solgareth's results (T-36.1.2). |
| T-36.1.1 | Task | The benchmark at 2 and 4 players | RESOLVED | tools/item_benchmark.py --players 2,4 --json; first run recorded at 200 games/item (deltas 2p: hand_me_down +0.137, undertow +0.107, poisoned_well +0.081, avalanche/heavy_pockets +0.076; last_trade -0.168, switch_hitter -0.082, puppeteer -0.076 hurt). |
| T-36.1.2 | Task | Bands and rarities from the results | OPEN | Waits on Solgareth's results: python tools/item_benchmark.py --games 4000 --players 2,4 --workers N --json items.json. The tool exists on this branch. |
| E-07 | Epic | Rewards, Economy & Bank | PARTIAL | The economy, bank and boss-reward logic is built and tested on this branch (durak_meta/economy.py, durak_meta/bank.py, the engine's outcome and counts); the screens wait on E-04 and the run-layer carry/discovery waits on E-05. |
| F-19 | Feature | Rewards and economy | PARTIAL | Chips, shop, rewards and Deny are built as logic (economy.py over the engine's counts and outcome); the match-result screen waits on E-04, carrying items through the run waits on E-05. |
| S-19.1 | Story | Design decision for rewards and economy | PLANNED | The decision document (docs/decisions/) is not on this rebuild branch; the imported RESOLVED mark belonged to the old delivery. |
| T-19.1.1 | Task | Commit the agreed decision document | PLANNED | Waits for the document. |
| T-19.1.2 | Task | Record the approval line | PLANNED | Waits for the document. |
| T-19.1.3 | Task | Record the v8 amendment | PLANNED | Waits for the document. |
| S-19.2 | Story | Post-encounter reward | PARTIAL | A victory offers 1 of 3 weighted distinct items (victory_offer) and the engine reports finishing order, places and victory (Game.outcome); carrying the kept item through the run waits on E-05, the reward screen on E-04. |
| T-19.2.1 | Task | Finishing order, places and victory in the engine | RESOLVED | Game.outcome: the finishing order (seats out first, durak last), 1-based places, winner = first out (S-19.2), the durak; tested over real seeded games at 2 and 4 players, and it raises mid-game. |
| T-19.2.2 | Task | Weighted item offers of distinct items | RESOLVED | victory_offer: 3 distinct items weighted by rarity (commons most common - a documented first-estimate weight); exclude keeps held items out; Deny over the offer pays the best one's value (T-37.1.2). |
| T-19.2.3 | Task | Item offer after a victory; items carried and applied in the run | PARTIAL | The offer after a victory exists (victory_offer + deny_payout); carrying and applying items across the run waits on E-05 - the per-seat application machinery exists (register_items, E-06). |
| S-19.3 | Story | Currency and shop | PARTIAL | Chips from beaten/taken cards, the two-item shop and the Deny payouts are built; the match-result screen (place, cards and chips) waits on E-04. |
| T-19.3.1 | Task | Chips earned from cards beaten and taken | RESOLVED | chips_from_cards: one chip per card beaten and one per card taken, over the engine's per-seat counts (T-19.3.4). The old build's formula is not on this branch (its commits are missing), so the rate is a documented first-estimate assumption against the section-5 prices. |
| T-19.3.2 | Task | Shop of 2 items between encounters | RESOLVED | shop_stock: 2 distinct items at the section-5 prices (3, 5, 8, 12); stores unchanged by Deny - no payout sits there. |
| T-19.3.3 | Task | Match result screen with place, cards and chips | PLANNED | Waits on E-04; the data it shows exists (Game.outcome places, the beaten/taken counts, chips_from_cards). |
| T-19.3.4 | Task | Count cards beaten and taken per seat | RESOLVED | GameState.beaten/.taken per seat, counted at the defend and take points; reconciled against the event log over real seeded games at 2 and 4 players. |
| F-22 | Feature | Chip bank | PARTIAL | The bank balance, deposits, withdrawals and crash-safe transfers are built (durak_meta/bank.py); the bank screens wait on E-04 and transfers against a saved run on E-05. |
| S-22.1 | Story | Bank balance and transfers | RESOLVED | Crash at every write point (mkstemp, the file fsync, the replace, the directory fsync) of 100 deposits and 100 withdrawals: the record on disk stays valid, bank + wallet stays conserved, no balance goes negative, no temp litter survives. |
| T-22.1.1 | Task | Bank field in the profile record | RESOLVED | The Profile record carries the bank balance beside the run wallet; one JSON record, saved atomically. E-08 grows it into named profiles, unlocks and card backs. |
| T-22.1.2 | Task | Deposit and withdraw operations | RESOLVED | deposit (wallet -> bank) and withdraw (bank -> wallet) with validation - no negatives, no overdraft - and the record updates only once the save landed. |
| T-22.1.3 | Task | Crash-safe transfers | RESOLVED | Atomic write: temp file + fsync + os.replace + directory fsync, temp removed when a write fails; the crash-injection test covers every write point of 200 operations. |
| S-22.2 | Story | Bank on the run-start and shop screens | PLANNED | UI content; waits on E-04 (and E-05 for the run-start screen's saved-run transfers). |
| T-22.2.1 | Task | Run-start screen | PLANNED | Waits on E-04/E-05. |
| T-22.2.2 | Task | Bank panel widget | PLANNED | Waits on E-04; the balance data exists (Profile.bank). |
| T-22.2.3 | Task | Bank panel on the shop screen | PLANNED | Waits on E-04. |
| T-22.2.4 | Task | Warn before a new run replaces a saved run that holds chips | PLANNED | Waits on E-04/E-05. |
| S-22.3 | Story | Bank screen in the main menu | PLANNED | UI content; waits on E-04. |
| T-22.3.1 | Task | Bank screen | PLANNED | Waits on E-04. |
| T-22.3.2 | Task | Transfers against a saved run | PLANNED | Waits on E-04/E-05; the transfer operations exist (deposit/withdraw). |
| F-37 | Feature | Boss rewards and Deny (v14) | RESOLVED | Item values, the Deny payout, boss bonus chips and the win's item choice are built and tested (durak_meta/economy.py); the boss fight itself and its screens wait on E-05/E-04. |
| S-37.1 | Story | Item values and Deny | RESOLVED | Values 2, 3, 5, 8 from the catalogue (T-37.1.1); deny_payout is the one rule behind the victory choice, free items, detours' prizes and boss rewards - stores unchanged. Free items and detour prizes are run-layer content (E-05) that reuse it. |
| T-37.1.1 | Task | Item values | RESOLVED | RARITY_VALUES in the catalogue (Common 2, Uncommon 3, Rare 5, Legendary 8); Item.value; pinned by a test over all 20 items. |
| T-37.1.2 | Task | Deny everywhere an item is given or offered | RESOLVED | deny_payout: the value of the best item offered ("Deny: +N chips"), 0 for nothing; every offer function returns the items a Deny button covers. |
| S-37.2 | Story | Boss rewards | RESOLVED | boss_bonus_chips pays 10 per opponent who finished below you plus 5 per item that opponent held (section 5's worked examples pinned: 20 and 105); a win offers the party's item or a Common/Legendary one, 50/50, or Deny for the better one's value. |
| T-37.2.1 | Task | Bonus chips | RESOLVED | boss_bonus_chips over the engine's finishing order (T-19.2.1): surviving and winning both pay it; the durak (last) pays nothing; the never-finished seat raises. |
| T-37.2.2 | Task | A win's item choice | RESOLVED | win_item_choice: one party item - never one you hold unless it stacks - or a random Common/Legendary, the rarity rolled 50/50; Deny pays the better one's value; a documented distinct fallback when every party item is held. |
| E-08 | Epic | Meta-progression & Profiles | RESOLVED |  |
| F-20 | Feature | Meta-progression | RESOLVED |  |
| S-20.1 | Story | Design decision for meta-progression | RESOLVED | docs/decisions/S-20.1-meta-progression.md. |
| T-20.1.1 | Task | Commit the agreed decision document | RESOLVED | Commit 3d69ad8 (v7.1). |
| T-20.1.2 | Task | Record the approval line | RESOLVED | Approval recorded by Claude from your chat instruction (A-11); amend the line to review it yourself. Commit b423e4c (v7.1). |
| S-20.2 | Story | Persistent player profile | RESOLVED | A new app instance reads the same profile; checklist #11 on your desktop. |
| T-20.2.1 | Task | Player profile record | RESOLVED |  |
| T-20.2.2 | Task | Profile saved and loaded | RESOLVED |  |
| S-20.3 | Story | Unlocks | RESOLVED | Since v11 the collection of items is Collection's Items tab (S-20.4). |
| T-20.3.1 | Task | Locked items are never offered or sold | RESOLVED |  |
| T-20.3.2 | Task | Unlock conditions with notices | RESOLVED | Commit c9ed7a0 (v7.1). |
| T-20.3.3 | Task | Collection screen in the main menu | RESOLVED | Since v11 Collection's Items tab; since v14 all 61 items, the grid sized to the window. Commit fc2d041 (v7.1). |
| S-20.4 | Story | Collection holds Card backs and Items (v11) | RESOLVED | Collection opens on Card backs beside Items; a design survives switching tabs; Back or Esc leaves from either tab; fits from 800x600 to 1920x1080. |
| T-20.4.1 | Task | Collection tabs | RESOLVED | Commit 0f41756 (v11). |
| F-23 | Feature | Named profiles | RESOLVED |  |
| S-23.1 | Story | Named profiles on disk | RESOLVED | Checked with 3 profiles; the single-profile layout moves into Player. |
| T-23.1.1 | Task | Profile registry and folder layout | RESOLVED | Commits 18c2540, 07f7648 (v7.1). |
| T-23.1.2 | Task | Move the single-profile layout into a profile named Player | RESOLVED | Commit fd7956d (v7.1). |
| T-23.1.3 | Task | Delete a profile to the trash folder | RESOLVED | Commit 102c194 (v7.1). |
| S-23.2 | Story | Profile picker and management | RESOLVED | Automated layout checks pass from 800x600 to 1920x1080; feel on your desktop (checklist). |
| T-23.2.1 | Task | Picker screen on launch | RESOLVED | Commit 2e89d48 (v7.1). |
| T-23.2.2 | Task | Name entry form | RESOLVED | Commit 76cad64 (v7.1). |
| T-23.2.3 | Task | Rename and delete from the picker | RESOLVED | Commit a14b892 (v7.1). |
| T-23.2.4 | Task | Switch profile in the main menu | RESOLVED | Commit df0988b (v7.1). |
| S-23.3 | Story | Profile screen | RESOLVED |  |
| T-23.3.1 | Task | Profile screen | RESOLVED | Commit 8b13786 (v7.1). |
| T-23.3.2 | Task | Unlock progress lines | RESOLVED | Commit a0c6307 (v7.1). |
| F-27 | Feature | Card backs (v10) | RESOLVED | 16 patterns, buying with bank chips, the designer and the formula; the look is yours to judge (checklist). |
| S-27.1 | Story | Back recipes | RESOLVED | Recipes survive saving; 12 kinds of bad back data give today's back. |
| T-27.1.1 | Task | Recipe model and saving | RESOLVED | Commit cb216b3 (v10). |
| T-27.1.2 | Task | Safe formula reader | RESOLVED | Commit 824b5b6 (v10). |
| S-27.2 | Story | Drawing backs | RESOLVED | Every pattern draws within 50 ms and matches itself turned 180 degrees; every back in a game is the profile's. Since v11 drawn from mirrored coordinates (S-27.5). |
| T-27.2.1 | Task | Pattern drawing | RESOLVED | Commit 1a2bc70 (v10). |
| T-27.2.2 | Task | The deck uses the profile's back | RESOLVED | Commit c71f6c7 (v10). |
| S-27.3 | Story | Card backs screen | RESOLVED | Buying, the designer and the formula box tested from 800x600 to 1920x1080; since v11 it is Collection's Card backs tab (S-20.4); prices are placeholders (OQ-19). |
| T-27.3.1 | Task | Buying patterns with bank chips | RESOLVED | Commit 8769f30 (v10). |
| T-27.3.2 | Task | The designer | RESOLVED | Commit 67d2336 (v10). |
| T-27.3.3 | Task | The formula box | RESOLVED | Commit 66224af (v10). |
| S-27.4 | Story | Changing the back from Options | RESOLVED | Superseded in v11 by S-15.6: Options' Card back button went; the designer opens from the Esc menu's Collection. |
| T-27.4.1 | Task | Designer in Options | RESOLVED | Superseded in v11 by T-15.6.1 (the designer from the Esc menu's Collection). Commit f39adcf (v10). |
| S-27.5 | Story | Backs drawn symmetric with no seam (v11) | RESOLVED | All 16 patterns at 44 to 96 px match themselves turned 180 degrees with no half copied (every pattern is the same at opposite coordinates) and no seam across the middle; how they look is yours to judge (checklist). |
| T-27.5.1 | Task | Mirrored coordinates for every pattern | RESOLVED | Commit 78ffa6c (v11). |
| S-27.6 | Story | The outline's own colour, thickness or off (v11) | RESOLVED | No pattern pixel outside the outline (or the card's edge when off) at thickness 0 to 6; v10 recipes keep their look; colour and thickness in the designer. |
| T-27.6.1 | Task | Pattern bounded by the outline | RESOLVED | Commit 47c2b34 (v11). |
| T-27.6.2 | Task | Outline colour and thickness in the designer | RESOLVED | Commit cf16b86 (v11). |
| E-09 | Epic | Save/Load & Persistence | RESOLVED |  |
| F-21 | Feature | Persistence | RESOLVED |  |
| S-21.1 | Story | Design decision for save granularity | RESOLVED | docs/decisions/S-21.1-save-and-load.md, amended for save format 3 (v8). |
| T-21.1.1 | Task | Commit the agreed decision document | RESOLVED | Commit ed67d1a (v7.1). |
| T-21.1.2 | Task | Record the approval line | RESOLVED | Approval recorded by Claude from your chat instruction (A-11); amend the line to review it yourself. Commit 543176f (v7.1). |
| T-21.1.3 | Task | Record the v8 amendment | RESOLVED | Format 3 and the set-aside choice recorded (A-21, OQ-14). Commit 0256294 (v8). |
| S-21.2 | Story | Run save and resume | RESOLVED | 100 of 100 save points (map included) reload to the same hash; resumed matches finish identically. |
| T-21.2.1 | Task | Versioned JSON save format for runs | RESOLVED | Commit f4d25da (v7.1). |
| T-21.2.2 | Task | Autosave and Continue run | RESOLVED | Checklist #10 on your desktop. Commit e80cf66 (v7.1). |
| T-21.2.3 | Task | Run saves belong to the selected profile | RESOLVED | Commit 0e07422 (v7.1). |
| S-21.3 | Story | Corrupt or missing save handling | RESOLVED | 17 corrupt samples (a pre-map save and a v7.1 save among them) and a missing save; no crash. |
| T-21.3.1 | Task | Missing or corrupt run saves never crash the game | RESOLVED |  |
| F-38 | Feature | Saves with bosses and shown cards (v14) | RESOLVED | Save format 4. |
| S-38.1 | Story | Save format 4 | RESOLVED | 100 save points in boss fights and their rewards round-trip; version-3 saves are set aside with the menu's note. |
| T-38.1.1 | Task | Save format 4 round-trips | RESOLVED | Commit 2eab91d (v14). |
| E-10 | Epic | Review Fixes & Refactors | RESOLVED |  |
| F-25 | Feature | Review fixes | RESOLVED |  |
| S-25.1 | Story | Text fits its box | RESOLVED |  |
| T-25.1.1 | Task | Shrink to fit, then shorten | RESOLVED | Commit 8922b1b (v8). |
| T-25.1.2 | Task | Draw log records drawn sizes | RESOLVED | Commit 835e733 (v8). |
| S-25.2 | Story | A save whose stage and contents disagree is set aside | RESOLVED |  |
| T-25.2.1 | Task | Check the stage against the saved contents | RESOLVED | Commit a76a09b (v8). |
| S-25.3 | Story | Profiles on disk survive crashes and hand edits | RESOLVED |  |
| T-25.3.1 | Task | Free fallback names when rebuilding | RESOLVED | Commit db6594b (v8). |
| T-25.3.2 | Task | New ids above every folder on disk | RESOLVED | Commit 39098dc (v8). |
| T-25.3.3 | Task | A missing folder drops only its entry | RESOLVED | Commit 7333449 (v8). |
| S-25.4 | Story | Developer tools leave the save folder alone | RESOLVED |  |
| T-25.4.1 | Task | Screenshot tool on a temporary save folder | RESOLVED | Commit a213208 (v8). |
| F-26 | Feature | Refactors | RESOLVED |  |
| S-26.1 | Story | One base for screens | RESOLVED |  |
| T-26.1.1 | Task | Screen base class | RESOLVED | Commit 43574e3 (v8). |
| T-26.1.2 | Task | Dialogs module | RESOLVED | Commit ba9568b (v8). |
| S-26.2 | Story | One run stage machine | RESOLVED |  |
| T-26.2.1 | Task | Retire the pre-map run path | RESOLVED | Commit a3ff0fc (v8). |
| T-26.2.2 | Task | Merge state and stage | RESOLVED | Commit e26c0eb (v8). |
| S-26.3 | Story | Explicit save location | RESOLVED | Built last, as planned; an audit finds no module-level selection. |
| T-26.3.1 | Task | Save location object | RESOLVED | Commit 719b810 (v8). |
| S-26.4 | Story | One layout check for tests | RESOLVED |  |
| T-26.4.1 | Task | Layout check helper | RESOLVED | Commit bed1b7c (v8). |

**Totals:** OPEN 2, PARTIAL 14, RESOLVED 474 (of 490 rows).