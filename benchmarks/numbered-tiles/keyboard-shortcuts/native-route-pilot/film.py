"""Synchronize the organizer cameras at the verified route change."""

import argparse
import json
from pathlib import Path
from runpy import run_path


def render(case, root, trace, video, keyboard):
    def turns(role):
        file = root / "games" / (case + "-" + role) / "game/turns.jsonl"
        return [json.loads(line) for line in file.read_bytes().splitlines()]

    difference = {}
    for control, candidate in zip(turns("selected"), turns("trial"), strict=True):
        if (control["tool"], control["params"]) != (
            candidate["tool"],
            candidate["params"],
        ):
            fields = ("frame", "tool", "params", "image_sha256")
            difference = {
                k: {field: r[field] for field in fields}
                for k, r in (("selected", control), ("trial", candidate))
            }
            break
    movie = run_path(str(keyboard / "film.py"))["movie"]
    report = json.loads((root / "evidence" / case / "result.json").read_bytes())
    left, right = (report["runs"][role] for role in ("selected", "trial"))
    if not report["passed"] or left["turns"] != right["turns"]:
        raise ValueError("Use a fully verified side-by-side game")
    saved = left["confirmed_swaps"] - right["confirmed_swaps"]
    seconds = left["won_s"] - right["won_s"]
    if saved <= 0 or seconds <= 0:
        raise ValueError("Choose a comparison where the candidate finished sooner")
    result = movie(
        case,
        root / "games",
        root / "evidence",
        trace,
        video,
        labels=("Selected player", "Native puzzle search"),
        revision_title="A shorter route from the same picture",
        first_difference=difference,
        finish_card=(
            f"{saved} fewer moves",
            f"Both answered all {left['turns']} turns. The shorter route finished {seconds:.1f} seconds sooner.",
        ),
    )
    return {**result, "first_different_control": difference}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("case")
    for name in ("root", "trace", "video", "receipt"):
        cli.add_argument(name, type=lambda s: Path(s).resolve())
    cli.add_argument(
        "--keyboard", type=Path, default=Path(__file__).resolve().parent.parent
    )
    a = cli.parse_args()
    result = render(a.case, a.root, a.trace, a.video, a.keyboard)
    a.receipt.write_text(json.dumps(result, indent=2) + "\n")
