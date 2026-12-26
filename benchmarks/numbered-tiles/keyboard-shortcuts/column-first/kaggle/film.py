"""Make the comparison from the Linux organizer's original cameras and swap observations."""

import argparse
from pathlib import Path
from runpy import run_path

from verify import KEYBOARD, read, save


def render(case, games, evidence, movie):
    score = read(evidence / "score.json")
    original = read(evidence / "result.json")
    if score["case"] != case or not score["same_opening"]:
        raise ValueError("The game or its opening differs from the scorecard")
    runs = {
        role: {
            "opening_frames": r["opening_frames"],
            "opening_ms": r["opening_ms"],
            "game": original["runs"][role],
        }
        for role, r in score["players"].items()
    }
    entries = [
        read(games / f"{case}-{role}/game/pictures.json")[0]["image"] for role in runs
    ]
    if entries[0] != entries[1]:
        raise ValueError("The first recorded pictures differ")
    return run_path(str(KEYBOARD / "prepared/film.py"))["film"](
        case,
        games,
        evidence,
        movie,
        report={"shuffle": score["shuffle"], "runs": runs},
        labels=(
            "Previous release" if case == "unseen" else "Selected release",
            "Downloaded from Kaggle",
        ),
        opening_title="A fresh board for the Kaggle player"
        if case == "unseen"
        else "Does the saved route match?",
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("case", choices=("known", "unseen"))
    for name in ("games", "evidence", "movie", "receipt"):
        cli.add_argument(name, type=Path)
    a = cli.parse_args()
    save(a.receipt, render(a.case, a.games, a.evidence, a.movie))
