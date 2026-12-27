"""Run the first pair of games on one registered organizer clock."""
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys

from build_player import BENCH, HERE, PARENT, SELECTED, build, digest, read

sys.path.insert(0, str(HERE.parent / "entry-frame"))
from ubuntu import HOST, LAST, board_kit


def prepare(root, evidence, protocol):
    selected = root / "selected"
    release = read(SELECTED / "selection.json")
    assert release["release"] == protocol["selected"]
    loader = run_path(str(HOST / "prepare.py"))
    loader["stage"](selected, notebook_release=release, keep_source_archive=True)
    shutil.copyfile(selected / "stage.json", evidence / "stage.json")
    kit = selected / "kit"
    parent = root / "parent"
    make_parent = run_path(str(PARENT / "build_trial.py"))["build_trial"]
    result = make_parent(selected / "practice-source.tar.gz", kit, parent)
    assert result == read(PARENT / "package.json")
    trial = root / "trial"
    result = build(parent / "practice-source.tar.gz", kit, trial)
    assert result == read(HERE / "package.json")
    for player in (parent, trial):
        for name in ("installed-tests.txt", "package.json"):
            shutil.copyfile(player / name, evidence / f"{player.name}-{name}")
    board_kit(kit, root / "board", protocol, loader["fetch"])


def play(root, case):
    if not __debug__:
        raise RuntimeError("Use assertions for the registered comparison")
    protocol = read(HERE / "protocol.json")
    board = protocol["boards"][case]
    evidence = root / "evidence"
    evidence.mkdir(parents=True)
    prepare(root, evidence, protocol)
    pack = run_path(str(LAST / "pack.py"))["pack"]
    failures = []
    for role in board["order"]:
        player = root / role
        source = player / ("source" if role == "selected" else "installed")
        book = player / "sdcp-contest.ipynb"
        assert digest(source / "falling_blocks.py") == protocol["modules"][role]
        pin = read((SELECTED if role == "selected" else HERE) / "package.json")
        assert digest(book) == pin["notebook"] and digest(source / "agent.py") == pin["agent"]
        output = root / "games" / role
        run = subprocess.run([
            sys.executable, "-B", LAST / "play.py", source, root / "board",
            book, output, "--salt", board["salt"],
        ])
        if run.returncode:
            failures.append(role)
        if (output / "practice.json").exists():
            pack(output, evidence / f"{case}-{role}.tar.xz")
    if failures:
        raise RuntimeError(f"Failed first games: {failures}")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=lambda p: Path(p).resolve())
    cli.add_argument("case", choices=read(HERE / "protocol.json")["boards"])
    play(**vars(cli.parse_args()))
