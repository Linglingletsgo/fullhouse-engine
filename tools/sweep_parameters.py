"""Run coarse local parameter sweeps for the Dominic bot."""

import argparse
import json
import os
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.run_benchmark import run_suite, summarize  # noqa: E402


def sweep_configs():
    return [
        {
            "name": "current",
            "env": {
                "DOMINIC_RFI_EXPLOIT_FOLD_RATE": "0.30",
                "DOMINIC_RIVER_PAIR_OVERBET_FOLD_AGGRESSION": "0.70",
                "DOMINIC_RIVER_WEAK_PAIR_FOLD_AGGRESSION": "0.55",
            },
        },
        {
            "name": "exploit_open",
            "env": {
                "DOMINIC_RFI_EXPLOIT_FOLD_RATE": "0.35",
                "DOMINIC_RIVER_PAIR_OVERBET_FOLD_AGGRESSION": "0.55",
                "DOMINIC_RIVER_WEAK_PAIR_FOLD_AGGRESSION": "0.45",
            },
        },
        {
            "name": "river_tighter",
            "env": {
                "DOMINIC_RFI_EXPLOIT_FOLD_RATE": "0.50",
                "DOMINIC_RIVER_PAIR_OVERBET_FOLD_AGGRESSION": "0.65",
                "DOMINIC_RIVER_WEAK_PAIR_FOLD_AGGRESSION": "0.55",
            },
        },
        {
            "name": "qualification_ev",
            "env": {
                "DOMINIC_RFI_EXPLOIT_FOLD_RATE": "0.30",
                "DOMINIC_RIVER_PAIR_OVERBET_FOLD_AGGRESSION": "0.70",
                "DOMINIC_RIVER_WEAK_PAIR_FOLD_AGGRESSION": "0.55",
            },
        },
    ]


def run_sweep(hands, seeds):
    hero_path = ROOT / "bots" / "dominic"
    original_env = {key: os.environ.get(key) for config in sweep_configs() for key in config["env"]}
    summaries = []
    try:
        for config in sweep_configs():
            os.environ.update(config["env"])
            results = run_suite(hero_path, hands, seeds)
            summary = summarize(results, hero_path.name)
            summary["config"] = config["name"]
            summary["env"] = dict(config["env"])
            summary["busts"] = sum(1 for result in results if result["chip_delta"].get(hero_path.name, 0) <= -10000)
            summaries.append(summary)
    finally:
        for key, value in original_env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
    return sorted(summaries, key=lambda item: (item["delta_per_hand"], -item["busts"]), reverse=True)


def main():
    parser = argparse.ArgumentParser(description="Sweep local exploit/risk parameters.")
    parser.add_argument("--hands", type=int, default=200)
    parser.add_argument("--seeds", default="1,2,3")
    parser.add_argument("--output", default=str(ROOT / "reports" / "sweep.json"))
    args = parser.parse_args()
    seeds = [int(item) for item in args.seeds.split(",") if item.strip()]
    summaries = run_sweep(args.hands, seeds)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(summaries, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(summaries, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
