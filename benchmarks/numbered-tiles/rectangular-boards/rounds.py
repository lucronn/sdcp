"""Play both frozen participants and photograph a solved reference for each layout."""
from argparse import ArgumentParser
from pathlib import Path
from play import play


def play_pair(live, upstream, kit, selected, trial, case):
    pair = (("selected", selected), ("trial", trial))
    order = reversed(pair) if case == "landscape" else pair
    for role, package in order:
        play(live, upstream, kit, package, case, role)
    play(live, upstream, kit, selected, case, "reference")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("live", "upstream", "kit", "selected", "trial"):
        cli.add_argument(name, type=lambda s: Path(s).resolve())
    cli.add_argument("cases", choices=("portrait", "landscape", "square"), nargs="+")
    args = cli.parse_args()
    for case in args.cases:
        play_pair(args.live, args.upstream, args.kit, args.selected, args.trial, case)
