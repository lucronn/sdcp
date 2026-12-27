"""Recheck one extracted pair against the published notebook and scorecard hashes."""
from argparse import ArgumentParser
from pathlib import Path

from verify import HERE, ROLES, SEEDS, STARTERS, check_game, read


def verify_pair(case, game, archive, source, kit):
    assert game in (STARTERS if case == "starters" else ("off_line",))
    cards = HERE/"results"/case
    for role in ROLES:
        run = read(cards/f"{role}-{game}.json")
        saved = read(cards/f"{role}-{game}.audit.json")
        checked = check_game(archive/role/game, run, case, source, kit)
        if checked != saved:
            raise ValueError(f"Audit differs for {case}, {role}, {game}")
        print(role, game, checked["pictures_verified"], "pictures,", checked["native_replies"], "replies")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=tuple(SEEDS))
    parser.add_argument("game", choices=("off_line", *STARTERS))
    for path in ("archive", "source", "kit"):
        parser.add_argument(path, type=lambda p: Path(p).resolve())
    verify_pair(**vars(parser.parse_args()))
