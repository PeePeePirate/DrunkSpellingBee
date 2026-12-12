"""Command line entry point: `spellingbee build`."""

from __future__ import annotations

import argparse
import datetime
import random
import sys
from pathlib import Path

from . import config
from .charades import pick_charades
from .dictionary import Dictionary
from .homophones import pick_homophones
from .words import NotEnoughWords, pick_word_sets
from .workbook import build_workbook


def _ask_int(label: str, value: int | None, default: int, interactive: bool, minimum: int = 1) -> int:
    if value is not None:
        return value
    if not interactive:
        return default
    while True:
        raw = input(f"{label} [{default}]: ").strip()
        if not raw:
            return default
        if raw.isdigit() and int(raw) >= minimum:
            return int(raw)
        print(f"  Please enter a whole number of at least {minimum}.")


def _ask_team_names(count: int, names: str | None, interactive: bool) -> list[str]:
    if names is None and interactive:
        names = input("Team names, comma-separated (blank = Team 1, Team 2, ...): ").strip()
    given = [n.strip() for n in (names or "").split(",") if n.strip()]
    return (given + [f"Team {i}" for i in range(len(given) + 1, count + 1)])[:count]


def _progress(label: str):
    def report(done: int, total: int):
        print(f"\r  {label}: {done}/{total}", end="", flush=True)
    return report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="spellingbee", description="Generate the Drunk Spelling Bee workbook.")
    sub = parser.add_subparsers(dest="command", required=True)
    b = sub.add_parser("build", help="Create the .xlsx for an event")
    b.add_argument("--year", type=int, default=datetime.date.today().year)
    b.add_argument("--words-per-level", type=int, help=f"words per grade level in each of the {config.NUM_WORD_SETS} sets")
    b.add_argument("--teams", type=int, help="number of teams")
    b.add_argument("--team-names", help='comma-separated, e.g. "Team Tipsy,Spell Yeah"')
    b.add_argument("--homophones", type=int, help="number of homophone rows")
    b.add_argument("--charades", type=int, help="number of charades prompts")
    b.add_argument("--charades-file", type=Path, default=Path("charades.txt"),
                   help="extra charades prompts, one per line (default: ./charades.txt if it exists)")
    b.add_argument("--seed", type=int, help="random seed, to reproduce the same workbook")
    b.add_argument("-o", "--output", type=Path, help="output path (default: spelling_bee_<year>.xlsx)")
    b.add_argument("--force", action="store_true", help="overwrite the output file if it exists")
    b.add_argument("-y", "--yes", action="store_true", help="use defaults instead of prompting")
    return parser


def build(args: argparse.Namespace) -> int:
    output = args.output or Path(f"spelling_bee_{args.year}.xlsx")
    if output.exists() and not args.force:
        print(f"{output} already exists. Use --force to overwrite or -o to pick another name.", file=sys.stderr)
        return 1

    interactive = not args.yes and sys.stdin.isatty()
    words_per_level = _ask_int("Words per grade level (per set)", args.words_per_level, config.DEFAULT_WORDS_PER_LEVEL, interactive)
    team_count = _ask_int("Number of teams", args.teams, config.DEFAULT_TEAMS, interactive)
    teams = _ask_team_names(team_count, args.team_names, interactive)
    homophone_count = _ask_int("Homophones", args.homophones, config.DEFAULT_HOMOPHONES, interactive, minimum=0)
    charade_count = _ask_int("Charades prompts", args.charades, config.DEFAULT_CHARADES, interactive, minimum=0)

    seed = args.seed if args.seed is not None else random.randrange(1_000_000)
    rng = random.Random(seed)
    dictionary = Dictionary()
    used: set[str] = set()

    print(f"Building {output} (seed {seed}). First runs look up ~1,000 words online; later runs use the cache.")
    try:
        word_sets = pick_word_sets(config.NUM_WORD_SETS, words_per_level, dictionary, rng, used, _progress("Spelling words"))
    except NotEnoughWords as exc:
        print(f"\n{exc}", file=sys.stderr)
        return 1
    print()
    homophones = pick_homophones(homophone_count, dictionary, rng, used, _progress("Homophones")) if homophone_count else []
    if homophone_count:
        print(f"\r  Homophones: {len(homophones)}/{homophone_count}")
    charades = pick_charades(charade_count, rng, args.charades_file)

    build_workbook(output, word_sets, homophones, charades, teams)
    print(f"Done: {output.resolve()}")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "build":
        return build(args)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
