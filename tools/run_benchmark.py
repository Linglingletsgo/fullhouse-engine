"""Run local benchmark tables for the Dominic bot."""

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from sandbox.match import run_match  # noqa: E402


REFERENCE_BOTS = [
    ROOT / "bots" / "aggressor",
    ROOT / "bots" / "mathematician",
    ROOT / "bots" / "shark",
    ROOT / "bots" / "template",
]
BENCHMARK_BOTS = sorted((ROOT / "bots" / "benchmark").glob("*"))


def build_tables(hero_path):
    opponents = [path for path in REFERENCE_BOTS + BENCHMARK_BOTS if path.exists()]
    tables = []
    for start in range(0, len(opponents), 5):
        table = opponents[start:start + 5]
        if len(table) < 5:
            table = (table + opponents)[:5]
        tables.append([hero_path] + table)
    return tables


def run_suite(hero_path, hands, seeds):
    results = []
    for table_index, table in enumerate(build_tables(hero_path)):
        for seed in seeds:
            bot_paths = {}
            for path in table:
                bot_id = path.name
                if bot_id in bot_paths:
                    bot_id = path.parent.name + "_" + bot_id
                bot_paths[bot_id] = str(path)
            result = run_match(
                match_id="bench_t{table}_s{seed}".format(table=table_index, seed=seed),
                bot_paths=bot_paths,
                n_hands=hands,
                verbose=False,
                seed=seed,
            )
            results.append(result)
    return results


def summarize(results, hero_id):
    deltas = [result["chip_delta"].get(hero_id, 0) for result in results]
    hands = sum(result["n_hands"] for result in results)
    errors = []
    for result in results:
        errors.extend(result["bot_errors"].get(hero_id, []))
    total_delta = sum(deltas)
    return {
        "hero_id": hero_id,
        "matches": len(results),
        "hands": hands,
        "total_delta": total_delta,
        "delta_per_hand": round(total_delta / float(max(1, hands)), 4),
        "min_match_delta": min(deltas) if deltas else 0,
        "max_match_delta": max(deltas) if deltas else 0,
        "hero_error_count": len(errors),
    }


def main():
    parser = argparse.ArgumentParser(description="Run benchmark matches for Dominic bot.")
    parser.add_argument("--hero", default=str(ROOT / "bots" / "dominic"))
    parser.add_argument("--hands", type=int, default=400)
    parser.add_argument("--seeds", default="11,23,37")
    parser.add_argument("--output", default=str(ROOT / "reports" / "benchmark.json"))
    args = parser.parse_args()

    hero_path = Path(args.hero)
    seeds = [int(item) for item in args.seeds.split(",") if item.strip()]
    results = run_suite(hero_path, args.hands, seeds)
    summary = summarize(results, hero_path.name)
    payload = {"summary": summary, "results": results}

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
