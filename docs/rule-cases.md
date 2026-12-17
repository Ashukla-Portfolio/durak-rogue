# Rule cases: framework and file format (T-02.1.1)

**Framework:** pytest. **Case files:** JSON (read with the standard library, no extra package).

Rule cases describe one game situation, one action, and the expected result. They live in
`tests/cases/*.json` and run as part of `python -m pytest`; each case shows up as its own
named test (`tests/test_rule_cases.py::test_rule_case[<name>]`).

## File shape

```json
{
  "description": "What this file covers",
  "cases": [ { ...case... }, { ...case... } ]
}
```

## Case fields

| Field | Required | Meaning |
|---|---|---|
| `name` | yes | Unique name; it is the test id. |
| `players` | yes | Seat count, 2–8. |
| `trump` | yes | Trump suit: `S`, `H`, `D` or `C`. |
| `hands` | yes | One list of cards per seat, seat 0 first. |
| `table` | no | Cards in play: list of `{"attack": card, "by": seat, "defence": card or null}`. Default empty. |
| `attacker` | no | Seat of the current (lead) attacker. Default 0. |
| `defender` | no | Seat of the current defender. Default: next seat holding cards after the attacker. |
| `phase` | no | `open` (opening attack), `offer` (pile-on offer round) or `defend` (defender's move). Default `open` if the table is empty, else `defend`. |
| `to_act` | no | Seat being offered (phase `offer`). Default: the attacker. |
| `cap` | no | Defence cap override. Default min(6, defender hand size + defences already played). |
| `deck` | no | Number of cards left in the deck. Default 0. |
| `action` | yes | The action to try (see below). |
| `expect` | yes | `"accepted"`, or the reason code it must be rejected with, e.g. `"NOT_ELIGIBLE"`. |

## Cards

Rank then suit: `9S`, `10H`, `QD`, `AC`. Ranks `2`–`10`, `J`, `Q`, `K`, `A`; suits `S` ♠, `H` ♥,
`D` ♦, `C` ♣. In two-deck games (5–8 players) the second copy of a card is written with `#2`,
e.g. `7S#2`.

## Actions

| `type` | Other fields | Meaning |
|---|---|---|
| `attack` | `seat`, `cards` (list) | Opening attack or pile-on (several cards allowed). |
| `pass` | `seat` | Decline a pile-on offer. |
| `defend` | `seat`, `card`, `target` (table index) | Beat one attack card. |
| `take` | `seat` | Defender picks up every card in play. |
| `transfer` | `seat`, `cards` (list) | Pass the attack on with cards of the rank in play. |
| `reveal` | `seat`, `card` | Pass the attack on by showing a trump of the rank in play. |

## Example

```json
{
  "name": "trump-beats-higher-plain-card",
  "players": 2,
  "trump": "H",
  "hands": [["10C"], ["9H", "KS"]],
  "table": [{"attack": "AS", "by": 0, "defence": null}],
  "attacker": 0,
  "phase": "defend",
  "action": {"type": "defend", "seat": 1, "card": "9H", "target": 0},
  "expect": "accepted"
}
```

## Adapters

The runner does not know the rules itself; it hands each case to an **adapter** that answers
"accepted" or a reason code. During E-01 a small stub adapter (`tests/stub_adapter.py`) handles
defence cases only. In E-02 the real engine adapter replaces it and the same files keep passing.
