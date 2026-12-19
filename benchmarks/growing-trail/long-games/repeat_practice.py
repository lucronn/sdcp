"""Repeat only public games that lost a registered measure, with the trial going first."""

from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys


def results(path):
    run = json.loads((path / "practice.json").read_bytes())
    values = {}
    for e in run["episodes"]:
        game = e["game"]
        if game == "off_line":
            value = [e["racing"]["best_visible"]]
        elif game == "blarglike":
            value = [e["displayed_peak"]["score"]]
        elif game == "asteroid_capitalist":
            value = [e["flight_earnings"]["confirmed_dollars"]]
        else:
            assert game == "cavebots"
            last = json.loads((path / "games" / game / "last-hud.json").read_bytes())
            value = [
                len(e["cave_builds"]["verified"]),
                e["cave_survival"]["best_battle_hud_interval"]["duration_s"],
                int(last["scene"] == "battle"),
            ]
        values[game] = value
    return values


def run(project, earlier, work):
    before, after = results(earlier / "linux-early"), results(work / "linux-trial")
    games = [
        key
        for key in before
        if any(b < a for a, b in zip(before[key], after[key], strict=True))
    ]
    (work / "repeat-plan.json").write_text(
        json.dumps(dict(control=before, trial=after, repeats=games), indent=2) + "\n"
    )
    ids = json.loads((work / "identity.json").read_bytes())
    for label, book, expected in (
        ("trial", work / "trial.ipynb", ids["candidate"]),
        ("control", earlier / "early.ipynb", ids["parent"]),
    ):
        assert sha256(book.read_bytes()).hexdigest() == expected
        for game in games:
            output = work / f"repeat-{label}-{game}"
            with output.with_suffix(".log").open("x") as log:
                subprocess.run(
                    [
                        sys.executable,
                        str(project / "practice_notebook.py"),
                        str(book),
                        str(output),
                        "--official",
                        str(project / "official"),
                        "--game",
                        game,
                        "--minutes",
                        ".5",
                        "--practice-date",
                        "2026-07-23",
                        "--hash-frames",
                        "--reuse-tool-catalog",
                        "--profile-decisions",
                    ],
                    cwd=project,
                    env=dict(os.environ, GGA_PER_GAME_CAP_S="340"),
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    check=True,
                )
            dest = work / "repeat-archives"
            dest.mkdir(exist_ok=True)
            subprocess.run(
                [
                    sys.executable,
                    str(work / "benchmarks/unfamiliar-paddle/pack.py"),
                    str(output),
                    str(dest / f"{label}-{game}.tar.xz"),
                ],
                check=True,
            )
    print(games, flush=True)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
