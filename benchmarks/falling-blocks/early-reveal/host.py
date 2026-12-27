"""Run one registered pair in order on a fresh hosted Linux machine."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys

from make import HERE, PREVIOUS, RELEASE, build

sys.path.insert(0, str(PREVIOUS))
from ubuntu import HOST, LAST, board_kit, read
from build import build as build_descent


def practice(root, board, group):
    protocol = read(HERE / "protocol.json")
    case = protocol["boards"][board]
    evidence = root / "evidence"
    evidence.mkdir(parents=True)
    selected = root / "selected"
    release = read(RELEASE / "selection.json")
    assert release["release"] == protocol["selected"]
    prepare = run_path(str(HOST / "prepare.py"))
    prepare["stage"](selected, notebook_release=release, keep_source_archive=True)
    shutil.copyfile(selected / "stage.json", evidence / "stage.json")
    kit = selected / "kit"
    paired = group == "paired"
    archive = selected / "practice-source.tar.gz"
    if paired:
        prior = root / "descent"
        if build_descent(archive, kit, prior) != read(PREVIOUS / "package.json"):
            raise ValueError("Unexpected descent build")
        archive = prior / "practice-source.tar.gz"
        shutil.copyfile(prior / "installed-tests.txt", evidence / "descent-tests.txt")
    variant = "combined" if paired else "reveal"
    trial = root / variant
    if build(archive, kit, trial, paired=paired) != read(HERE / "packages.json")[variant]:
        raise ValueError(f"Unexpected {variant} build")
    for name in ("package.json", "installed-tests.txt"):
        shutil.copyfile(trial / name, evidence / name)

    game = root / "practice"
    board_kit(kit, game, protocol, prepare["fetch"])
    pack = run_path(str(LAST / "pack.py"))["pack"]
    failed = []
    for role in case[group]:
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
    cli.add_argument("board", choices=["c", "d"])
    cli.add_argument("group", choices=["plain", "paired"])
    args = cli.parse_args()
    practice(args.root, args.board, args.group)
