"""Build a Fullhouse-compatible bot.zip submission."""

import argparse
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def build_package(bot_dir, output_path):
    bot_dir = Path(bot_dir)
    output_path = Path(output_path)
    bot_py = bot_dir / "bot.py"
    data_dir = bot_dir / "data"
    if not bot_py.exists():
        raise FileNotFoundError("missing bot.py at %s" % bot_py)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.write(bot_py, "bot.py")
        if data_dir.exists():
            for path in sorted(data_dir.rglob("*")):
                if path.is_file():
                    if path.suffix == ".py":
                        raise ValueError("data/ may not contain Python files: %s" % path)
                    archive.write(path, "data/" + str(path.relative_to(data_dir)))
    return output_path


def main():
    parser = argparse.ArgumentParser(description="Package Dominic bot for Fullhouse submission.")
    parser.add_argument("--bot-dir", default=str(ROOT / "bots" / "dominic"))
    parser.add_argument("--output", default=str(ROOT / "dist" / "dominic_bot.zip"))
    args = parser.parse_args()
    output = build_package(Path(args.bot_dir), Path(args.output))
    print("wrote %s" % output)


if __name__ == "__main__":
    main()
