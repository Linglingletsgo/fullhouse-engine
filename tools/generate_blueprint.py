"""Generate compact preflop and postflop blueprint data for the bot."""

import argparse
import json
from pathlib import Path


RANKS = "AKQJT98765432"
RANK_VALUE = {rank: 14 - index for index, rank in enumerate(RANKS)}
PREMIUM = {"AA", "KK", "QQ", "JJ", "TT", "AKs", "AKo", "AQs"}
STRONG = {"AQo", "AJs", "ATs", "KQs", "KQo", "KJs", "QJs", "JTs", "99", "88"}
SPECULATIVE = {"T9s", "98s", "87s", "76s", "65s", "54s", "QTs", "KTs", "A9s"}
RFI_NOTATION = {
    "LJ": (17.6, "66+,A3s+,K8s+,Q9s+,J9s+,T9s,ATo+,KJo+,QJo"),
    "HJ": (21.4, "55+,A2s+,K6s+,Q9s+,J9s+,T9s,98s,87s,76s,ATo+,KTo+,QTo+"),
    "CO": (27.8, "33+,A2s+,K3s+,Q6s+,J8s+,T7s+,97s+,87s,76s,A8o+,KTo+,QTo+,JTo"),
    "BTN": (43.5, "33+,A2s+,K2s+,Q3s+,J4s+,T6s+,96s+,85s+,75s+,64s+,53s+,A4o+,K8o+,Q9o+,J9o+,T8o+,98o"),
    "SB": (62.3, "22+,A2s+,K2s+,Q2s+,J2s+,T3s+,94s+,84s+,74s+,63s+,53s+,43s,A2o+,K4o+,Q5o+,J7o+,T7o+,96o+,86o+,76o"),
}


def build_blueprint():
    preflop = {}
    combo_count = 0
    for index, high in enumerate(RANKS):
        for low in RANKS[index:]:
            if high == low:
                key = high + low
                combos = 6
                preflop[key] = _entry_for_hand(key, combos)
                combo_count += combos
            else:
                suited = high + low + "s"
                offsuit = high + low + "o"
                preflop[suited] = _entry_for_hand(suited, 4)
                preflop[offsuit] = _entry_for_hand(offsuit, 12)
                combo_count += 16

    return {
        "metadata": {
            "version": 1,
            "description": "Compact blueprint thresholds for Fullhouse 6-max NLHE bot.",
            "hand_class_count": len(preflop),
            "combo_count": combo_count,
        },
        "preflop": preflop,
        "rfi_ranges": _build_rfi_ranges(),
        "postflop_thresholds": {
            "flop": {"value_bet": 0.78, "continue": 0.42, "semi_bluff": 0.34},
            "turn": {"value_bet": 0.80, "continue": 0.46, "semi_bluff": 0.38},
            "river": {"value_bet": 0.84, "continue": 0.52, "semi_bluff": 1.00},
        },
        "spr_buckets": {
            "low": {"max": 2.0, "value_fraction": 0.95, "bluff_fraction": 0.35},
            "medium": {"max": 6.0, "value_fraction": 0.72, "bluff_fraction": 0.45},
            "high": {"max": 99.0, "value_fraction": 0.55, "bluff_fraction": 0.38},
        },
    }


def _entry_for_hand(hand, combos):
    strength = _strength(hand)
    hand_class = _hand_class(hand, strength)
    return {
        "class": hand_class,
        "combos": combos,
        "strength": round(strength, 4),
        "open_threshold": round(1.0 - strength, 4),
        "call_threshold": round(max(0.12, 0.72 - strength * 0.52), 4),
        "three_bet_threshold": round(max(0.05, 0.88 - strength * 0.62), 4),
    }


def _build_rfi_ranges():
    ranges = {}
    for position, (percent, notation) in RFI_NOTATION.items():
        hands = sorted(_expand_range(notation), key=_hand_sort_key)
        ranges[position] = {
            "percent": percent,
            "source": "PokerCoaching 6-max 100bb implementable RFI range",
            "notation": notation,
            "hands": hands,
        }
    return ranges


def _expand_range(notation):
    hands = set()
    for raw_token in notation.split(","):
        token = raw_token.strip()
        if not token:
            continue
        if token.endswith("+"):
            hands.update(_expand_plus_token(token[:-1]))
        else:
            hands.add(token)
    return hands


def _expand_plus_token(token):
    if len(token) == 2 and token[0] == token[1]:
        start_index = RANKS.index(token[0])
        return {rank + rank for rank in RANKS[:start_index + 1]}
    if len(token) == 3 and token[2] in {"s", "o"}:
        high, low, suitedness = token[0], token[1], token[2]
        high_index = RANKS.index(high)
        low_index = RANKS.index(low)
        return {
            high + candidate + suitedness
            for candidate in RANKS[high_index + 1:low_index + 1]
        }
    return {token}


def _hand_sort_key(hand):
    high = RANK_VALUE.get(hand[0], 0)
    low = RANK_VALUE.get(hand[1], 0)
    suitedness = 2 if len(hand) == 2 else (1 if hand.endswith("s") else 0)
    return (-high, -low, -suitedness, hand)


def _strength(hand):
    if hand in PREMIUM:
        return 0.92 + (0.06 if hand in {"AA", "KK"} else 0.0)
    if hand in STRONG:
        return 0.74
    if hand in SPECULATIVE:
        return 0.58
    if len(hand) == 2:
        return 0.45 + RANK_VALUE[hand[0]] / 32.0
    high = RANK_VALUE[hand[0]]
    low = RANK_VALUE[hand[1]]
    gap = high - low
    suited_bonus = 0.08 if hand.endswith("s") else 0.0
    connected_bonus = 0.06 if gap <= 1 else 0.0
    ace_bonus = 0.07 if hand[0] == "A" else 0.0
    raw = (high + low) / 31.0 + suited_bonus + connected_bonus + ace_bonus - 0.20 - max(0, gap - 4) * 0.015
    return max(0.05, min(0.86, raw))


def _hand_class(hand, strength):
    if len(hand) == 2:
        if hand in {"AA", "KK", "QQ", "JJ", "TT"}:
            return "premium_pair"
        return "pair"
    if hand in PREMIUM:
        return "premium_broadway"
    if hand in STRONG:
        return "strong_broadway"
    if hand in SPECULATIVE:
        return "speculative_suited"
    if strength >= 0.62:
        return "playable"
    return "trash"


def write_blueprint(output_path):
    blueprint = build_blueprint()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(blueprint, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return blueprint


def main():
    parser = argparse.ArgumentParser(description="Generate compact blueprint JSON for Dominic bot.")
    parser.add_argument(
        "--output",
        default="bots/dominic/data/blueprint.json",
        help="Output JSON path.",
    )
    args = parser.parse_args()
    blueprint = write_blueprint(Path(args.output))
    print(
        "wrote {hands} hand classes / {combos} combos to {path}".format(
            hands=blueprint["metadata"]["hand_class_count"],
            combos=blueprint["metadata"]["combo_count"],
            path=args.output,
        )
    )


if __name__ == "__main__":
    main()
