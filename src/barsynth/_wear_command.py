"""Command line: `barsynth-wear charts worn --kind tilt --level 3`."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import WEAR_KINDS, __version__, wear_dataset


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="barsynth-wear", description="Make clean chart images look scanned, blurry or photographed."
    )
    parser.add_argument("source", type=Path, help="a folder with an images folder inside")
    parser.add_argument("target", type=Path, help="a new folder for the result")
    parser.add_argument("--kind", required=True, choices=WEAR_KINDS)
    parser.add_argument(
        "--level", required=True, type=int, choices=range(1, 6), help="1 is light, 5 is heavy"
    )
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--version", action="version", version=__version__)
    args = parser.parse_args(argv)
    try:
        count = wear_dataset(args.source, args.target, args.kind, args.level, seed=args.seed)
    except (OSError, ValueError, KeyError) as error:
        print(f"barsynth-wear: {error}", file=sys.stderr)
        return 1
    print(f"Wrote {count} charts to {args.target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
