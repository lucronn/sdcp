"""Render both original Linux games, using the independently verified moves and timing."""

from argparse import ArgumentParser
import json
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent


def render(games, evidence, destination):
    live = json.loads((evidence / "live.json").read_bytes())
    measured = json.loads((evidence / "result.json").read_bytes())
    runs = {}
    for role in ("selected", "trial"):
        row = live["players"][role]
        game = measured["runs"][role]
        runs[role] = {
            "opening_ms": row["opening_ms"],
            "opening_frames": row["first_frames"],
            "game": game,
        }
    report = {"shuffle": measured["shuffle"], "runs": runs}
    return run_path(str(HERE.parent / "film.py"))["film"](
        "gap-a",
        games,
        evidence,
        destination,
        report=report,
        labels=("Selected release", "Downloaded from Kaggle"),
        opening_title="Did Kaggle’s version keep the second turn?",
    )


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("games", "evidence", "output", "receipt"):
        cli.add_argument(field, type=Path)
    a = cli.parse_args()
    a.receipt.write_text(json.dumps(render(a.games, a.evidence, a.output), indent=2) + "\n")
