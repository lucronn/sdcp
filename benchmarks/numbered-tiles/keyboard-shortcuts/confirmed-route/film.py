"""Render a side-by-side from the recorded cameras and the independently scored moves."""
import argparse
import json
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent


def render(case, root, trace, destination):
    def read(path):
        return json.loads(path.read_bytes())
    def turns(role):
        path = root / "games" / f"{case}-{role}" / "game/turns.jsonl"
        return [json.loads(line) for line in path.read_bytes().splitlines()]
    score = read(root / case / "result.json")
    left, right = (score["runs"][k] for k in ("selected", "trial"))
    if not score["passed"] or read(trace)["matching_decisions"] != right["turns"]:
        raise ValueError("This replay needs a verified pair of complete games")
    difference = {}
    for a, b in zip(turns("selected"), turns("trial"), strict=True):
        if (a["tool"], a["params"]) != (b["tool"], b["params"]):
            difference = {"selected": a, "trial": b}
            break
    saved = left["confirmed_swaps"] - right["confirmed_swaps"]
    duration = left["won_s"] - right["won_s"]
    if saved <= 0 or duration <= 0:
        raise ValueError("Choose a filmed pair with a measured earlier finish")
    movie = run_path(str(HERE.parent / "film.py"))["movie"]
    return movie(case, root / "games", root, trace, destination, first_difference=difference,
                 labels=("Released player", "Rechecks the route"),
                 revision_title="A shorter finish from this board",
                 finish_card=(f"{saved} fewer slides", f"The revised player solved the same puzzle {duration:.1f} seconds sooner."))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("case")
    for name in ("root", "trace", "movie", "receipt"):
        cli.add_argument(name, type=Path)
    a = cli.parse_args()
    receipt = render(a.case, a.root, a.trace, a.movie)
    a.receipt.write_text(json.dumps(receipt, indent=2) + "\n")
