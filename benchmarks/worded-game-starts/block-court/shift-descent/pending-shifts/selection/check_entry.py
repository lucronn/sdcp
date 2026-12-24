"""Compare the complete selected-workspace game with board C's original camera and controls."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from live_linux import BENCH, HERE, WORD_GAMES, Episode, measured, read, retain


def compare(evidence):
    book = read(HERE / "release.json")["notebook"]
    control = Episode(HERE.parent / "c-revised", book, seconds=60)
    repeat = Episode(evidence / "c-entry", book, seconds=60)
    layout = dict(
        read(WORD_GAMES / "block-court/cameras.json")["C"],
        day="2026-12-24",
        seed_salt="paired-shift-descent-c",
    )
    observed = measured(repeat, layout, evidence / "c-entry")
    assert control.practice["seed"] == repeat.practice["seed"]
    decisions = ["frame", "tool", "params"]
    actions = sum(
        all(a[k] == b[k] for k in decisions)
        for a, b in zip(control.rows, repeat.rows, strict=True)
    )
    pictured = sum(
        a["image_sha256"] == b["image_sha256"]
        for a, b in zip(control.rows, repeat.rows, strict=True)
    )
    assert control.by_frame.keys() == repeat.by_frame.keys()
    frames = sum(
        value == repeat.by_frame[key] for key, value in control.by_frame.items()
    )
    return {
        "notebook": book,
        "seed": observed["seed"],
        "replies": len(repeat.rows),
        "matching_actions": actions,
        "matching_decision_pictures": pictured,
        "matching_camera_frames": frames,
        "camera_frames": len(control.by_frame),
        "lines": observed["lines"],
        "placements": observed["placements"],
        "verified": actions == pictured == len(repeat.rows) == 299
        and frames == len(repeat.by_frame) == 1196
        and not observed["missing_frames"]
        and not observed["unscored_spawns"]
        and observed["lines"]
        == read(HERE.parent / "results.json")["games"]["c"]["revised"]["lines"],
    }


def play(project, kit, output):
    output.mkdir(parents=True, exist_ok=False)
    book = project / "runs/verified-notebooks/current.ipynb"
    if sha256(book.read_bytes()).hexdigest() != read(HERE / "release.json")["notebook"]:
        raise ValueError(
            "Sync this workspace to the published selection before starting the repeat"
        )
    assert read(kit / "games.json")["default_viewport"] == [960, 760]
    with (output / "game.log").open("x") as log:
        subprocess.run(
            [
                sys.executable,
                BENCH / "unfamiliar-paddle/play.py",
                project,
                kit,
                book,
                output / "c-entry",
                "blocks",
                "--minutes",
                "1",
                "--day",
                "2026-12-24",
                "--seed-salt",
                "paired-shift-descent-c",
            ],
            stdout=log,
            stderr=subprocess.STDOUT,
            check=True,
        )
    target = output / "evidence"
    target.mkdir()
    retain(output, ("c-entry",), target)
    return compare(target)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    actions = cli.add_subparsers(dest="mode", required=True)
    game = actions.add_parser("play")
    for name in ("project", "kit", "output"):
        game.add_argument(name, type=lambda value: Path(value).resolve())
    audit = actions.add_parser("check")
    audit.add_argument("evidence", type=Path)
    args = cli.parse_args()
    if args.mode == "play":
        result = play(args.project, args.kit, args.output)
        (args.output / "entry.json").write_text(json.dumps(result, indent=2) + "\n")
    else:
        result = compare(args.evidence)
        assert result == read(HERE / "entry.json")
    print(json.dumps(result, indent=2))
    if not result["verified"]:
        raise SystemExit("The installed entry differs from the candidate game")
