"""Stand-in rules adapter for E-01 (replaced by the real engine in E-02).

It understands only "defend" actions, which is enough to exercise the case
runner. Reason codes match the ones the real engine uses.
"""

RANKS = {"2": 2, "3": 3, "4": 4, "5": 5, "6": 6, "7": 7, "8": 8, "9": 9,
         "10": 10, "J": 11, "Q": 12, "K": 13, "A": 14}


def parse(card: str) -> tuple[int, str]:
    """'10H#2' -> (10, 'H'). The copy marker does not affect strength."""
    text = card.split("#")[0]
    return RANKS[text[:-1]], text[-1]


def beats(defence: str, attack: str, trump: str) -> bool:
    d_rank, d_suit = parse(defence)
    a_rank, a_suit = parse(attack)
    if d_suit == a_suit:
        return d_rank > a_rank          # same suit: strictly higher
    return d_suit == trump              # different suit: only a trump beats


def stub_adapter(case: dict) -> str:
    action, table = case["action"], case.get("table", [])
    if action["type"] != "defend":
        raise NotImplementedError("the stub adapter only handles defend actions")
    attacker = case.get("attacker", 0)
    defender = case.get("defender", (attacker + 1) % case["players"])
    if action["seat"] != defender:
        return "NOT_YOUR_TURN"
    if action["card"] not in case["hands"][defender]:
        return "CARD_NOT_IN_HAND"
    if not 0 <= action["target"] < len(table):
        return "NO_SUCH_ATTACK"
    pair = table[action["target"]]
    if pair.get("defence"):
        return "ALREADY_DEFENDED"
    if not beats(action["card"], pair["attack"], case["trump"]):
        return "DOES_NOT_BEAT"
    return "accepted"
