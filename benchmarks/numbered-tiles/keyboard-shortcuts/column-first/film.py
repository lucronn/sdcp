"""Show the verified change of route and its first differing arrow from the original Mac games."""

import json
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent


def render(case, root, trace, destination):
    turns = {}
    for role in ("selected", "trial"):
        path = root / "games" / f"{case}-{role}" / "game/turns.jsonl"
        turns[role] = {
            r["frame"]: r
            for line in path.read_bytes().splitlines()
            if (r := json.loads(line))
        }
    fork = {}
    for frame, a in turns["selected"].items():
        b = turns["trial"].get(frame)
        if b and (a["tool"], a["params"]) != (b["tool"], b["params"]):
            fork = {
                k: {
                    field: r[field]
                    for field in ("frame", "tool", "params", "image_sha256")
                }
                for k, r in (("selected", a), ("trial", b))
            }
            break
    movie = run_path(str(HERE.parent / "film.py"))["movie"]
    receipt = movie(
        case,
        root / "games",
        root / "evidence",
        trace,
        destination,
        revision_title="Try the left column first",
        labels=("Selected player", "Checks a second route"),
        first_difference=fork,
    )
    return {**receipt, "first_different_control": fork}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("case")
    for name in ("root", "trace", "video", "receipt"):
        cli.add_argument(name, type=Path)
    a = cli.parse_args()
    result = render(a.case, a.root, a.trace, a.video)
    a.receipt.write_text(json.dumps(result, indent=2) + "\n")
