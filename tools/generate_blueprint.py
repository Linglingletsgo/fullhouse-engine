"""Generate compact preflop and postflop blueprint data for the bot."""

import argparse
import json
from pathlib import Path


RANKS = "AKQJT98765432"
RANK_VALUE = {rank: 14 - index for index, rank in enumerate(RANKS)}
PREMIUM = {"AA", "KK", "QQ", "JJ", "TT", "AKs", "AKo", "AQs"}
STRONG = {"AQo", "AJs", "ATs", "KQs", "KQo", "KJs", "QJs", "JTs", "99", "88"}
SPECULATIVE = {"T9s", "98s", "87s", "76s", "65s", "54s", "QTs", "KTs", "A9s"}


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
