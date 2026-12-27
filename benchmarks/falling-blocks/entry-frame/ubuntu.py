"""Build from the selected public archive and play the two registered notebooks."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys

from build import BENCH, HERE, build

LAST = HERE.parent / "placement/last-column"
HOST = BENCH / "submission-output/public-roster/hosted-linux"
SELECTED = BENCH / "maze-reserves/harvest-step"


def read(path):
    return json.loads(path.read_bytes())


def board_kit(kit, destination, protocol, fetch):
    destination.mkdir()
    for folder in ("gga", "kaggle_evaluation"):
        shutil.copytree(kit / folder, destination / folder)
    shutil.copyfile(LAST / "games.json", destination / "games.json")
    board = fetch(protocol["asset"])
    if sha256(board).hexdigest() != protocol["asset_sha256"]:
        raise ValueError("The practice board changed")
    (destination / "assets").mkdir()
    (destination / "assets/board.html").write_bytes(board)


def practice(root, board):
    protocol = read(HERE / "protocol.json")
    case = protocol["boards"][board]
    evidence = root / "evidence"
    evidence.mkdir(parents=True)
    selected = root / "selected"
    trial = root / "trial"
    release = read(SELECTED / "selection.json")
    assert release["release"] == protocol["selected"]
    prepare = run_path(str(HOST / "prepare.py"))
    prepare["stage"](selected, notebook_release=release, keep_source_archive=True)
    kit = selected / "kit"
    candidate = build(selected / "practice-source.tar.gz", kit, trial)
    if candidate != read(HERE / "package.json"):
        raise ValueError("The trial build differs from the registered one")
    for path in (selected / "stage.json", trial / "package.json", trial / "installed-tests.txt"):
        shutil.copyfile(path, evidence / path.name)
    game = root / "practice"
    board_kit(kit, game, protocol, prepare["fetch"])
    pack = run_path(str(LAST / "pack.py"))["pack"]
    failed = []
    for role in case["order"]:
        player = root / role
        source = player / ("source" if role == "selected" else "installed")
        if sha256((source / "falling_blocks.py").read_bytes()).hexdigest() != protocol["modules"][role]:
            raise ValueError(f"Unexpected {role} controller")
        output = root / "games" / role
        result = subprocess.run([
            sys.executable, "-B", LAST / "play.py", source, game, player / "sdcp-contest.ipynb",
            output, "--salt", case["salt"],
        ])
        if result.returncode:
            failed.append(role)
        if (output / "practice.json").exists():
            pack(output, evidence / f"{board}-{role}.tar.xz")
    if failed:
        raise RuntimeError(f"Failed first games: {failed}")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=lambda s: Path(s).resolve())
    cli.add_argument("board", choices=["a", "b"])
    args = cli.parse_args()
    practice(args.root, args.board)
