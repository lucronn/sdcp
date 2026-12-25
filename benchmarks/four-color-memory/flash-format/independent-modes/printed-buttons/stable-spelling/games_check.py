"""Run the two installed notebook entry points and independently score their saved cameras."""
from argparse import ArgumentParser
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "word-shapes/other-button/per-word"
sys.path.insert(0, str(HERE.parent / "word-shapes"))
import games

NEW = (1560, 990, "2029-10-13", "stable-spelling")
FIXTURES = {
    "recovery": games.CASES["new-transfer"],
    "unseen": (("Stone Arch Mode", "Slate Creek Mode"), NEW),
    "duplicate": (("Stone Arch Mode", "Stone Arch Mode"), NEW),
}


def pins():
    return {name: games.read(folder / "candidate.json") for name, folder in (("previous", PREVIOUS), ("trial", HERE))}


def play(root, kit, previous, trial, case=None, offline=None):
    games.run(root, kit, previous, trial, offline, only=case, fixtures=FIXTURES, builds=pins())


def audit(root, output, case=None):
    headings = games.read(PREVIOUS / "scoring-headings.json") | games.read(HERE / "headings.json")
    games.score(root, output, only=case, fixtures=FIXTURES, builds=pins(), headings=headings)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("play")
    for key in ("root", "kit", "previous", "trial"):
        run.add_argument(key, type=Path)
    run.add_argument("--case", choices=FIXTURES)
    run.add_argument("--offline", type=Path)
    score = commands.add_parser("score")
    score.add_argument("root", type=Path)
    score.add_argument("output", type=Path)
    score.add_argument("--case", choices=FIXTURES)
    args = parser.parse_args()
    if args.command == "play":
        play(args.root.resolve(), args.kit.resolve(), args.previous.resolve(), args.trial.resolve(), args.case, args.offline)
    else:
        audit(args.root.resolve(), args.output.resolve(), args.case)
