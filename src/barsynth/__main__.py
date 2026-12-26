"""Command line: `barsynth FOLDER --count 100`."""

from __future__ import annotations

import argparse
import sys

from . import __version__, write_dataset, write_tricks


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="barsynth", description="Write random bar charts with exact labels."
    )
    parser.add_argument("folder", help="output folder, new or empty")
    parser.add_argument("--count", type=int, default=100, help="number of charts (default: 100)")
    parser.add_argument("--seed", type=int, default=0, help="first seed (default: 0)")
    parser.add_argument("--language", choices=["en", "ar"], default="en", help="ar is Arabic (default: en)")
    parser.add_argument(
        "--tricks", action="store_true", help="write charts that a bar chart reader should refuse"
    )
    parser.add_argument("--version", action="version", version=__version__)
    args = parser.parse_args(argv)
    if args.tricks and args.language != "en":
        parser.error("trick charts are only made in English")
    try:
        if args.tricks:
            folder = write_tricks(args.folder, args.count, seed=args.seed)
        else:
            folder = write_dataset(args.folder, args.count, seed=args.seed, language=args.language)
    except (OSError, RuntimeError, ValueError) as error:
        print(f"barsynth: {error}", file=sys.stderr)
        return 1
    print(f"Wrote {args.count} charts to {folder}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
