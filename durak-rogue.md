# durak-rogue v14 design: boss fights, 20 hand items, Deny for chips, one power budget

Status: **agreed design for workplan v14** (F-31 to F-38), 2026-12-28, from Solgareth's requests and
answers. **Built** together with v13 (card faces) on 2026-12-28 after Solgareth's OK; section 8 records
what building changed or settled (plan v14.1). Numbers marked *estimate* are
replaced by the simulations Solgareth runs (section 6); the 20 items' names and rules, the builds and
the parties are designs for Solgareth to amend (A-29).

## 1. Decided

| Topic | Answer |
|---|---|
| Reveals | Seeing other players' cards (not the trump Reveal that passes an attack on). |
| Where bosses are | Every layer with exactly one node, except the run's first layer. |
| Survive or win | Surviving a boss (not the durak) and winning it (first out) are separate results; a win confers more. |
| Bonus chips | Surviving or winning pays 10 chips for each opponent who finished below you, plus 5 for each item that opponent held. |
| Win's item | Choose between an item the boss party held and a random item, 50% Common / 50% Legendary; or turn both down for chips. |
| Tier targets | The player's chance of losing, with a typical run's items: 35, 40, 45 and 50% for tiers 1 to 4. |
| Before the fight | The party only; in the fight their items show at their seats, as opponents' items already do (S-18.5). |
| New items | Found like any item (offers, stores, free items, detour opponents); none locked. |
| Timing | Plan v14 now; build v13 and v14 together. |
| Deny | Everywhere you're given or offered an item: the choice after a victory, free items, detour prizes, boss rewards. |
| Chip values | Each item has a value by rarity: Common 2, Uncommon 3, Rare 5, Legendary 8. The Deny button pays the value (of the best item offered, when there are several) into the run's chips. |
| Boss items | Any item, old or new. |
| Scaling | Bosses scale with the number of players: Skyrim-like "parties" of opponents carrying items, several equivalent options per difficulty tier (section 3). |
| Power budget | The AI learns to use cards it is shown; all 61 items are re-measured with one method in 2- and 4-player games; Solgareth runs the simulations. |

## 2. The 20 hand items

Mechanics: **see** (a card of another hand is shown to the holder; the player sees it face up in that
seat's box, the AI plays with it), **swap** (two cards change hands), **give** (one of the holder's
cards goes into another hand), **draw** (another player draws from the deck, or refills to more than 6).
"The player on your left" is the one you attack when you lead (in a 2-player game, your opponent).
"Lowest" means as today's items: plain cards before trumps, lowest rank first. Random choices use
the game's own seeded stream, so a replay gives the same game. All 20 act inside a match, so
opponents can hold them too.

Points are a first *estimate* of strength (Common 1, Uncommon 2, Rare 3, Legendary 4), used only to
size the boss parties until measured.

### Common (5)

| Item | Mechanic | Rule |
|---|---|---|
| Peek | see | At the start of each match you see 1 random card of each opponent's hand. |
| Card Counter | see | You remember the cards opponents take from the table: you see them in their hands until they're played. |
| Trump Tell | see | Whenever an opponent draws a trump from the deck, you see it. |
| Trade Winds | swap | At the start of each match your lowest card is swapped with a random card of the player on your left. |
| Heavy Pockets | draw | The player on your left draws up to 7 cards instead of 6. |

### Uncommon (5)

| Item | Mechanic | Rule |
|---|---|---|
| Trump Sniffer | see | You see every trump in every opponent's hand. |
| Snoop | see | At the start of each match you see the 2 highest cards of each opponent. |
| Bait and Switch | swap | When you take, one random card you took is swapped for a random card of the player who led the attack. |
| Hand-Me-Down | give | When a defender takes an attack you led, your lowest card goes into their hand with it. |
| Overflow | draw | When a defender beats every card of an attack you led, they draw 1 extra card from the deck. |

### Rare (5)

| Item | Mechanic | Rule |
|---|---|---|
| X-Ray Specs | see | You see the hand of whoever you face: the defender when you attack, the lead attacker when you defend. |
| Switch Hitter | swap | At the start of each turn you defend, your lowest card is swapped for a random card of the lead attacker. |
| Last Trade | swap | Once the deck is empty, at the end of each turn your lowest card is swapped for a random card of the opponent holding the fewest cards. |
| Avalanche | draw | Every opponent draws up to 7 cards instead of 6. |
| Undertow | draw | When a defender takes an attack you led, they also draw 2 cards from the deck at once. |

### Legendary (5)

| Item | Mechanic | Rule |
|---|---|---|
| Open Book | see | Every opponent's hand is open to you. |
| Grand Larceny | swap | Once per match, when the deck runs out, you swap hands with the opponent holding the fewest cards, if they hold fewer than you. |
| Puppeteer | see + swap | You see the hand of the player on your left, and at the start of every turn your lowest card is swapped for a random card of theirs. |
| Poisoned Well | draw | Every opponent draws up to 8 cards instead of 6. |
| Croupier | see + draw | You see every card an opponent draws from the deck, and whenever an opponent beats a card you played, they draw 1 extra card. |

## 3. Boss fights

### Builds (synergized item sets)

The three builds you asked for, made for a 2-player fight, and reused inside bigger parties:

| Build | Items | Synergy | Points (estimate) |
|---|---|---|---|
| The Peeper (2) | Trump Sniffer + Small Change | Knows where your trumps are and piles on low 2s to 4s you'd waste trumps on. | 4 |
| The Hustler (3) | Bait and Switch + Switch Hitter + Pass the Buck | Every time it defends or takes, it trades its worst cards to the attacker. | 7 |
| The Avalanche (4) | Heavy Pockets + Overflow + Undertow + Iron Wall | You keep filling up while it never defends more than 3. | 9 |

Minions in a party carry one random match item of the tier's rarity (as detour opponents do today):
a Common in tiers 1 and 2, an Uncommon in tiers 3 and 4.

### Parties: 16 options in 4 tiers (Skyrim-like leveled encounters)

The k-th boss of a run uses tier min(k, 4). A party is eligible only if its number of opponents is
within the opponent ceiling at that point of the run (R-15), so bosses grow with the table; the duel
of each tier is always eligible. Among the eligible options of the tier, one is picked from the map's
seeded stream. Options within a tier are meant to be equally hard; section 6 measures that.

| # | Tier | Shape | Opponents | Items carried | Item count | Points (estimate) |
|---|---|---|---|---|---|---|
| P1 | 1 | Duel | 1 | The Peeper | 2 | 4 |
| P2 | 1 | Pair | 2 | Common · Common | 2 | 2 |
| P3 | 1 | Trio | 3 | Common ×3 | 3 | 3 |
| P4 | 1 | Leader and minion | 2 | Trump Sniffer · Common | 2 | 3 |
| P5 | 2 | Duel | 1 | The Hustler | 3 | 7 |
| P6 | 2 | Pair | 2 | The Peeper · Common | 3 | 5 |
| P7 | 2 | Gang | 4 | Common ×4 | 4 | 4 |
| P8 | 2 | Leader and minions | 3 | The Peeper · Common ×2 | 4 | 6 |
| P9 | 3 | Duel | 1 | The Avalanche | 4 | 9 |
| P10 | 3 | Pair | 2 | The Hustler · The Peeper | 5 | 11 |
| P11 | 3 | Gang | 5 | Uncommon ×5 | 5 | 10 |
| P12 | 3 | Leader and minions | 4 | The Hustler · Common ×3 | 6 | 10 |
| P13 | 4 | Champion | 1 | The Avalanche + Open Book | 5 | 13 |
| P14 | 4 | Two leaders | 2 | The Avalanche · The Hustler | 7 | 16 |
| P15 | 4 | Horde | 7 | Uncommon ×7 | 7 | 14 |
| P16 | 4 | Court | 5 | The Hustler · Uncommon ×4 | 7 | 15 |

Bigger parties carry more points because a player's chance of being the durak falls as the table
grows (1 in 2 heads-up, 1 in 8 at eight seats); the simulations decide how much more.

### The fight and its reward

- A boss node shows on the map as its own kind ("Boss"). Before the fight a screen names the party's
  opponents and the tier, not their items. In the fight each opponent's items show at its seat, as
  opponents' items already do; a seat whose tiles don't fit shows "+N", and clicking lists them all.
- The fight is a normal match. Losing (being the durak) ends the run as today, unless an item
  forgives it. Chips are earned as in any game.
- **Surviving** (not the durak, someone else out first): bonus chips, 10 for each opponent who
  finished below you plus 5 for each item that opponent held.
- **Winning** (first out): the same bonus chips (every opponent finished below you), and a choice of
  two items: one the party held (picked at random from its items, never one you hold unless it
  stacks) or a random item that is Common or Legendary, 50/50; or Deny for the better one's value.

### Deny for chips

Every item gets a `value` from its rarity (Common 2, Uncommon 3, Rare 5, Legendary 8), and every
Deny button shows and pays that value ("Deny: +5 chips"); with several items offered, the best one's.
Deny is added to the choice after a victory (today it has no skip), free items, detour prizes and
boss rewards. Stores are unchanged.

## 4. What the engine, AI and screens need

- **Knowledge:** the game state keeps, for each seat, the cards of other hands it has been shown.
  A known card stops being known when it's played or discarded and follows its card when it changes
  hands in front of the knower. Seat views gain those cards (still nothing else of other hands).
- **Swaps, gives and extra draws:** new rule-hook points (start of a turn, a defence beaten, a take
  by another seat, a seat's refill target set by another seat's items), with the game's seeded stream
  for random picks, so replays and saves stay exact.
- **AI using what it sees:** when attacking, lead and pile on ranks the defender is known not to beat
  and avoid ranks it could pass on; when defending, take early against attackers known to hold many
  cards they can add. Without items it knows nothing extra, so today's play doesn't change.
- **Screens:** cards you've been shown, face up and small in their owner's seat box; an eye mark on
  your own cards an opponent has seen; move-list lines for swaps, gives and extra draws; the Boss node,
  the pre-fight party screen, the two-item reward with Deny, and Deny on the other item screens.

## 5. Chips and economy

Deny's values are about two thirds of shop prices (3, 5, 8, 12), so buying back what you turned down
costs more than you got. Boss bonus chips come on top of the chips the game earns, and they are large
next to store prices: winning against the tier-1 duel (1 opponent, 2 items) pays 20; against a
7-opponent horde carrying 7 items, 105. Worth watching in play.

## 6. Simulations to run (on Solgareth's machine)

**One power budget for all 61 items.** Each item held by the AI in seat 0, against the same seeded
games without items, at 2 and at 4 players, 4,000 games each. Per player count, power = the larger of
the relative cut in losses and the relative gain in victories; an item's power is the mean of the
two. Rarity bands are then set from the 61 results (today's medians: 12, 28, 41 and 80%), and items
outside their band move rarity or have a number changed (a card count, a draw target), then are
measured again.

    python tools/item_benchmark.py --games 4000 --players 2,4 --workers N --json items.json

About 456,000 games: some 24 minutes on 2 cores (measured as built), about 6 on 8. `--games 1000`
gives a quick look.

**Party difficulty.** Each of the 16 parties against a player seat holding nothing, and holding a
seeded set of 2, 4, 6 or 8 random match items (roughly what a run has by each tier), 2,000 games each;
reported: the player's loss and victory rates.

    python tools/boss_bench.py --games 2000 --workers N --json parties.json

About 160,000 games: some 18 minutes on 2 cores (measured as built: the 5- to 8-player parties are
slow), about 5 on 8. From the results, options in a tier are tuned until their loss rates sit within 5
points of the tier's target (section 1).

Send back the two JSON files and I'll set the bands, move or retune items and adjust the parties.

## 7. Settled

Every question of the draft is answered (section 1). Plan v14 builds the engine, AI, screens, items,
bosses, rewards and saves; T-34.2.4 (tuning the parties) and T-36.1.2 (setting the bands) wait for
the results of the two simulations Solgareth runs.

## 8. As built (2026-12-28, plan v14.1)

- **AI with known cards (S-32.1), as measured** over two-player games with Open Book: it leads the
  cheapest card of 10 or lower the defender is known not to beat, adds cards the defender is known not
  to beat first (at any rank), and as defender takes at once when attackers are known to hold 2 or more
  cheap cards it couldn't beat. Avoiding ranks the defender could pass on raised losses (51.5% against
  49.3%) and was dropped; leading what the defender can only beat expensively did worse still. Result:
  48.3% losses using what it sees against 49.25% ignoring it, over the same 4,000 games.
- **Timing:** Overflow's and Croupier's extra cards come at the end of the turn, after the refill, so
  they are extra. X-Ray Specs faces the defender whenever its holder isn't defending. Grand Larceny
  looks once, at the first turn end with the deck gone. Bait and Switch acts after the older taking
  items (Pickpocket, Pass the Buck, ...).
- **Refills:** a seat's target is 6, plus its own items' change (Light Pack, Featherweight), plus the
  largest raise any other seat's items give it (two holders of Avalanche still make 7).
- **On screen:** cards you were shown are a counted line of ranks and drawn suits on the seat box's
  bottom line ('seen 9♠, 10♥ +3'), small faces being unreadable at that size; the eye mark sits on
  the card's top edge above its index corner. Move-list lines name cards only for moves the viewer took
  part in.
- **Bosses:** a boss's party is chosen when its layer becomes the next layer (as a game's opponent
  count is drawn then), because the ceiling depends on the games survived by then; once chosen it never
  changes and is saved with the map. The pre-fight screen names opponents by build, 'Minion', 'The
  Leader' or 'The Champion'. A boss win's two items replace the usual three; neither is ever a locked
  item; with every party item held, only the random one is offered.
- **Deny:** on free items and detours' prizes Deny replaces Ignore, which paid nothing.
- **Saves:** format 4; what each seat was shown is rebuilt by replaying the match and is covered by the
  save's state hash.
- **Still to do:** T-34.2.4 (tune the parties) and T-36.1.2 (set the bands) from the two JSON files of
  section 6.

  