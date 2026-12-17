# Ticket status (delivery, 2026-12-17)

Generated from workplan v2. Status codes as in the plan. E-01 to E-05: every ticket not listed as
PARTIAL is RESOLVED with its check automated (see the commit that names it). E-06 to E-09 were
skipped for now by decision; their design stories stay OPEN and implementation stories BLOCKED.

| ID | Tier | Item | Status | Note |
|---|---|---|---|---|
| E-01 | Epic | Foundation & Tooling | PARTIAL | Waits on S-02.2. |
| F-01 | Feature | Project scaffold | RESOLVED |  |
| S-01.1 | Story | Reproducible environment | RESOLVED |  |
| T-01.1.1 | Task | Create repo layout with separate engine and UI packages | RESOLVED |  |
| T-01.1.2 | Task | Pin dependency versions (pygame-ce, newest stable Python at the pinning date) | RESOLVED |  |
| T-01.1.3 | Task | Minimal entry point that opens a window | RESOLVED | Real-time 60 s run, at the end of each epic (pytest -m epic_end). |
| S-01.2 | Story | Engine/UI boundary enforced automatically | RESOLVED |  |
| T-01.2.1 | Task | Add import-boundary check to the test run | RESOLVED |  |
| F-02 | Feature | Test and CI harness | PARTIAL | Waits on S-02.2. |
| S-02.1 | Story | Declarative rule-case runner | RESOLVED |  |
| T-02.1.1 | Task | Choose test framework and case-file format | RESOLVED |  |
| T-02.1.2 | Task | Implement the case runner | RESOLVED |  |
| S-02.2 | Story | CI on push | PARTIAL | Workflow in place; needs one real push to GitHub (yours). |
| T-02.2.1 | Task | Configure the CI workflow | PARTIAL | Workflow file done and checked; a real CI run needs a GitHub push (yours). |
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
| F-06 | Feature | Defence and turn resolution | RESOLVED |  |
| S-06.1 | Story | Same-suit defence | RESOLVED |  |
| T-06.1.1 | Task | Same-suit comparator | RESOLVED |  |
| S-06.2 | Story | Trump defence | RESOLVED |  |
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
| S-08.4 | Story | Full-game random simulation gate | RESOLVED | 10 seeded games each at 2, 4, 8 players (agreed volume); tools/simulate.py runs any size. |
| T-08.4.1 | Task | Random-legal game driver | RESOLVED |  |
| T-08.4.2 | Task | Per-step invariants (conservation, one durak, action limit) | RESOLVED |  |
| T-08.4.3 | Task | Batch run and report | RESOLVED |  |
| E-03 | Epic | Opponent AI | RESOLVED |  |
| F-09 | Feature | AI framework | RESOLVED |  |
| S-09.1 | Story | Agent interface | RESOLVED | 30 seeded games (agreed volume). |
| T-09.1.1 | Task | Define the agent interface | RESOLVED |  |
| T-09.1.2 | Task | Runner validation of returned actions | RESOLVED |  |
| S-09.2 | Story | Seat controller abstraction | RESOLVED |  |
| T-09.2.1 | Task | Controller abstraction and binding | RESOLVED |  |
| S-09.3 | Story | AI responses to pile-on offers | RESOLVED | 10 seeded six-player games (agreed volume). |
| T-09.3.1 | Task | Offer response in the agent interface | RESOLVED |  |
| T-09.3.2 | Task | Stall detector | RESOLVED |  |
| F-10 | Feature | Baseline and heuristic AI | RESOLVED |  |
| S-10.1 | Story | Random-legal benchmark agent | RESOLVED |  |
| T-10.1.1 | Task | Random-legal agent | RESOLVED | Suite: 30 seeded games; benchmark: 1,000. |
| T-10.1.2 | Task | Benchmark harness reporting durak rate per seat | RESOLVED | Benchmark, 1,000 games: seats 26.1 / 28.6 / 21.8 / 23.5%. |
| S-10.2 | Story | Defence and take-or-defend heuristic | RESOLVED | Benchmark: 2.8% (< 20%). |
| T-10.2.1 | Task | Defence card selection | RESOLVED |  |
| T-10.2.2 | Task | Decision to defend or take | RESOLVED |  |
| S-10.3 | Story | Attack and pile-on heuristic | RESOLVED | Benchmark: 9.3% (< 20%). |
| T-10.3.1 | Task | Opening card choice | RESOLVED |  |
| T-10.3.2 | Task | Pile-on card choice honouring eligibility | RESOLVED | 10 seeded six-player games (agreed volume). |
| S-10.4 | Story | Transfer and reveal heuristic | RESOLVED | Benchmark: 18.6% (<= 25%), 1,328 transfers, 470 reveals. |
| T-10.4.1 | Task | Transfer decision | RESOLVED |  |
| T-10.4.2 | Task | Reveal decision | RESOLVED |  |
| S-10.5 | Story | Composite benchmark gate | RESOLVED | Benchmark: 8.0% / 0.2% / 0.0% at 2 / 4 / 8 players. |
| T-10.5.1 | Task | Run and record the composite benchmark | RESOLVED |  |
| E-04 | Epic | Game UI & Input (pygame, including hot-seat) | PARTIAL | Waits on S-12.1 review and a short real-desktop play-through. |
| F-12 | Feature | Table rendering | PARTIAL | Waits on S-12.1 review. |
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
| F-13 | Feature | Human input | RESOLVED |  |
| S-13.1 | Story | Playing cards with the mouse | RESOLVED | Click-then-target input; 20 rapid clicks = 1 action. |
| T-13.1.1 | Task | Hit-testing and card selection | RESOLVED |  |
| T-13.1.2 | Task | Action buttons (take, reveal and pass) | RESOLVED |  |
| T-13.1.3 | Task | Illegal-action feedback | RESOLVED |  |
| S-13.2 | Story | Choosing which attacks to defend | RESOLVED |  |
| T-13.2.1 | Task | Defence-target selection | RESOLVED |  |
| T-13.2.2 | Task | Show returned cards | RESOLVED |  |
| S-13.3 | Story | Pile-on prompts | RESOLVED |  |
| T-13.3.1 | Task | Offer prompt | RESOLVED |  |
| T-13.3.2 | Task | Add and pass controls | RESOLVED |  |
| F-14 | Feature | Local hot-seat | RESOLVED |  |
| S-14.1 | Story | Seat setup (quick play) | RESOLVED |  |
| T-14.1.1 | Task | Seat configuration model and validation | RESOLVED |  |
| T-14.1.2 | Task | Seat setup screen | RESOLVED |  |
| S-14.2 | Story | Hand-privacy handoff | RESOLVED | Every frame of 3 complete hot-seat games checked via the draw log (34-221 handoffs each). |
| T-14.2.1 | Task | Handoff interstitial | RESOLVED |  |
| T-14.2.2 | Task | Active-seat-only hand rendering | RESOLVED |  |
| S-14.3 | Story | Hot-seat limited to quick play | RESOLVED |  |
| T-14.3.1 | Task | Fix the seat configuration for runs | RESOLVED |  |
| F-15 | Feature | Game flow screens | RESOLVED |  |
| S-15.1 | Story | Game-over screen | RESOLVED |  |
| T-15.1.1 | Task | Game-over screen | RESOLVED |  |
| S-15.2 | Story | Pause and quit | RESOLVED | Real time in the suite: 30 s pause. |
| T-15.2.1 | Task | Pause overlay | RESOLVED |  |
| S-15.3 | Story | Main menu | RESOLVED |  |
| T-15.3.1 | Task | Main menu screen and routing | RESOLVED |  |
| E-05 | Epic | Run & Encounter Structure | RESOLVED |  |
| F-16 | Feature | Run state machine | RESOLVED |  |
| S-16.1 | Story | Run creation with seed | RESOLVED |  |
| T-16.1.1 | Task | Run object and seeded random stream | RESOLVED |  |
| S-16.2 | Story | Encounter loop | RESOLVED | 100 scripted runs + 500-encounter run (scripted outcomes) + 10 real seeded runs. |
| T-16.2.1 | Task | Encounter advance logic | RESOLVED |  |
| T-16.2.2 | Task | Run termination on durak | RESOLVED |  |
| S-16.3 | Story | Run-end summary and score | RESOLVED |  |
| T-16.3.1 | Task | Run summary screen | RESOLVED |  |
| F-17 | Feature | Encounter generation | RESOLVED |  |
| S-17.1 | Story | Opponent-count bounds | RESOLVED |  |
| T-17.1.1 | Task | Bounded encounter configuration | RESOLVED |  |
| S-17.2 | Story | Opponent count scales across a run | RESOLVED |  |
| T-17.2.1 | Task | Opponent schedule stored as data | RESOLVED |  |
| T-17.2.2 | Task | Generator reads the schedule | RESOLVED |  |
| S-17.3 | Story | Endless run with no other end state | RESOLVED |  |
| T-17.3.1 | Task | Remove or forbid any other end transition | RESOLVED |  |
| E-06 | Epic | Modifiers & Relics (placeholder; content UNCONFIRMED) | OPEN | Skipped for now (decision). |
| F-18 | Feature | Modifier and relic system | OPEN | Skipped for now (decision). |
| S-18.1 | Story | Design decision for modifiers and relics | OPEN | Skipped for now (decision). |
| T-18.1.1 | Task | Draft at least two candidate models | OPEN | Skipped for now (decision). |
| T-18.1.2 | Task | Owner review and approval | OPEN | Skipped for now (decision). |
| S-18.2 | Story | Engine hook points | BLOCKED | Skipped for now (decision). |
| S-18.3 | Story | Modifier content set | BLOCKED | Skipped for now (decision). |
| S-18.4 | Story | Modifier display and selection UI | BLOCKED | Skipped for now (decision). |
| E-07 | Epic | Rewards & Economy (placeholder; content UNCONFIRMED) | OPEN | Skipped for now (decision). |
| F-19 | Feature | Rewards and economy | OPEN | Skipped for now (decision). |
| S-19.1 | Story | Design decision for rewards and economy | OPEN | Skipped for now (decision). |
| T-19.1.1 | Task | Draft the decision document | OPEN | Skipped for now (decision). |
| T-19.1.2 | Task | Owner review and approval | OPEN | Skipped for now (decision). |
| S-19.2 | Story | Post-encounter reward | BLOCKED | Skipped for now (decision). |
| S-19.3 | Story | Currency and shop | BLOCKED | Skipped for now (decision). |
| E-08 | Epic | Meta-progression (placeholder; content UNCONFIRMED) | OPEN | Skipped for now (decision). |
| F-20 | Feature | Meta-progression | OPEN | Skipped for now (decision). |
| S-20.1 | Story | Design decision for meta-progression | OPEN | Skipped for now (decision). |
| T-20.1.1 | Task | Draft the decision document | OPEN | Skipped for now (decision). |
| T-20.1.2 | Task | Owner review and approval | OPEN | Skipped for now (decision). |
| S-20.2 | Story | Persistent player profile | BLOCKED | Skipped for now (decision). |
| S-20.3 | Story | Unlocks | BLOCKED | Skipped for now (decision). |
| E-09 | Epic | Save/Load & Persistence (placeholder; content UNCONFIRMED) | OPEN | Skipped for now (decision). |
| F-21 | Feature | Persistence | OPEN | Skipped for now (decision). |
| S-21.1 | Story | Design decision for save granularity | OPEN | Skipped for now (decision). |
| T-21.1.1 | Task | Draft the decision document | OPEN | Skipped for now (decision). |
| T-21.1.2 | Task | Owner review and approval | OPEN | Skipped for now (decision). |
| S-21.2 | Story | Run save and resume | BLOCKED | Skipped for now (decision). |
| S-21.3 | Story | Corrupt or missing save handling | BLOCKED | Skipped for now (decision). |

**Totals:** BLOCKED 9, OPEN 20, PARTIAL 8, RESOLVED 181 (of 218 rows).
