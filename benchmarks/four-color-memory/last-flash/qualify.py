"""Reconcile the original one-minute cameras, four stock games and both Ubuntu saves."""

import argparse
import json
from pathlib import Path
import sys

from measure import HERE, compare, measure, read

BENCH = HERE.parents[1]
sys.path.insert(0, str(BENCH / "submission-output/public-roster/hosted-linux"))
from qualification import circuit, verify_saves


def saves(folder, candidate, notebook):
    return verify_saves(folder, candidate, notebook, read(HERE / "package.json")["native_helpers"])


def qualify(root, notebook):
    previous = read(
        BENCH
        / "worded-game-starts/block-court/shift-descent/pending-shifts/selection/release.json"
    )
    candidate = read(HERE / "release.json")
    builds, cases, labels = (
        read(HERE / n) for n in ("builds.json", "cases.json", "linux-digits.json")
    )
    mac = measure(root / "mac-games")
    assert mac == read(HERE / "results.json")
    linux = {
        c: compare(root / "linux-games", c, labels, builds, cases) for c in ("e", "f")
    }
    for case, game in linux.items():
        assert game["seed"] == mac["games"][case]["seed"]
    stock = {
        host: circuit(root / (host + "-stock"), previous, candidate)
        for host in ("mac", "linux")
    }
    layouts = saves(root / "linux-stock/candidate/saves", candidate, notebook)
    qualified = (
        mac["registered_game_comparison_passed"]
        and all(
            g["seconds_saved_to_seven"] is not None
            and g["seconds_saved_to_seven"] >= 1
            and g["round_gain"] >= 0
            for g in linux.values()
        )
        and any(g["round_gain"] > 0 for g in linux.values())
        and all(g["qualifies"] for games in stock.values() for g in games.values())
    )
    return dict(
        qualified=qualified, linux_games=linux, stock=stock, save_layouts=layouts
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("evidence", type=Path)
    cli.add_argument("notebook", type=Path)
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    result = qualify(args.evidence, args.notebook)
    if args.write:
        (HERE / "qualification.json").write_text(json.dumps(result, indent=2) + "\n")
    else:
        assert result == read(HERE / "qualification.json")
    print("Qualified:", result["qualified"])
    if not result["qualified"]:
        raise SystemExit("The two fresh sequences or the stock games missed qualification.")
