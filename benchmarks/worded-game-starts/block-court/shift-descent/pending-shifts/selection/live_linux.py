"""Play one registered Tetris pair on an independent host and keep its camera receipts."""

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
WORD_GAMES = HERE.parents[3]
BENCH = WORD_GAMES.parent
ROAD = BENCH / "moving-lanes/transfer/color-reads/learned-bounds/road-margins"
HOST = BENCH / "submission-output/public-roster/hosted-linux"
sys.path.insert(0, str(WORD_GAMES))
from prepare import prepare_games

sys.path.insert(0, str(HERE.parents[1]))
from audit import Episode, measured, read, retain


def score(board, evidence):
    layout = read(WORD_GAMES / "block-court/cameras.json")[board.upper()]
    salt = {"c": "paired-shift-descent-c", "d": "count-unseen-shifts-d"}[board]
    layout = dict(layout, day="2026-12-24", seed_salt=salt)
    pins = read(HERE.parent / "notebooks.json")
    games = {}
    for role in ("release", "revised"):
        folder = evidence / f"{board}-{role}"
        episode = Episode(folder, pins[role], seconds=60)
        games[role] = measured(episode, layout, folder)
    assert games["release"]["seed"] == games["revised"]["seed"]
    return games


def play(board, root):
    root.mkdir(parents=True, exist_ok=False)
    evidence = root / "evidence"
    evidence.mkdir()
    roles = ("release", "revised") if board == "c" else ("revised", "release")
    size = read(WORD_GAMES / "block-court/cameras.json")[board.upper()]["viewport"]
    salt = {"c": "paired-shift-descent-c", "d": "count-unseen-shifts-d"}[board]
    game_kit = root / "board-kit"
    for role in roles:
        release = (ROAD if role == "release" else HERE) / "release.json"
        install = root / ("install-" + role)
        subprocess.run(
            [sys.executable, HOST / "prepare.py", install, "--release-file", release],
            check=True,
        )
        shutil.copy2(install / "stage.json", evidence / f"{role}-stage.json")
        if not game_kit.exists():
            game_kit.mkdir()
            for package in ("gga", "kaggle_evaluation"):
                shutil.copytree(install / "kit" / package, game_kit / package)
            prepare_games(game_kit, size)
        label = f"{board}-{role}"
        with (evidence / (label + ".log")).open("x") as out:
            subprocess.run(
                [
                    sys.executable,
                    BENCH / "unfamiliar-paddle/play.py",
                    install / "source",
                    game_kit,
                    install / "sdcp-contest.ipynb",
                    root / label,
                    "blocks",
                    "--minutes",
                    "1",
                    "--day",
                    "2026-12-24",
                    "--seed-salt",
                    salt,
                ],
                check=True,
                stdout=out,
                stderr=subprocess.STDOUT,
            )
        retain(root, (label,), evidence)
    data = score(board, evidence)
    (evidence / "score.json").write_text(json.dumps(data, indent=2) + "\n")
    print(
        {role: (g["lines"], g["placements"], g["replies"]) for role, g in data.items()}
    )
    if any(
        g["replies"] != 299 or g["missing_frames"] or g["unscored_spawns"]
        for g in data.values()
    ):
        raise ValueError("Incomplete camera or input evidence")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("board", choices=["c", "d"])
    cli.add_argument("output", type=Path)
    cli.add_argument(
        "--check", action="store_true", help="Recount a downloaded evidence directory"
    )
    args = cli.parse_args()
    if args.check:
        assert score(args.board, args.output) == read(args.output / "score.json")
    else:
        play(args.board, args.output.resolve())
