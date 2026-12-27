"""Build the pinned notebooks and play a first pair under the organizer clock."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys

from install import EARLY, HERE, install, read
from host import HOST, LAST, board_kit, build, build_descent
from make import PREVIOUS, RELEASE


def prepare_players(root, evidence, protocol, group):
    selected = root / "selected"
    release = read(RELEASE / "selection.json")
    assert release["release"] == protocol["selected"]
    prepare = run_path(str(HOST / "prepare.py"))
    prepare["stage"](selected, notebook_release=release, keep_source_archive=True)
    shutil.copyfile(selected / "stage.json", evidence / "stage.json")
    kit = selected / "kit"
    descent = root / "descent"
    result = build_descent(selected / "practice-source.tar.gz", kit, descent)
    assert result == read(PREVIOUS / "package.json")
    builds = [descent]
    if group == "shift":
        combined = root / "combined"
        result = build(descent / "practice-source.tar.gz", kit, combined, paired=True)
        assert result == read(EARLY / "packages.json")["combined"]
        trial = root / "trial"
        result = install(combined / "practice-source.tar.gz", kit, trial)
        assert result == read(HERE / "package.json")
        builds.extend([combined, trial])
    for player in builds:
        for name in ("installed-tests.txt", "package.json"):
            shutil.copyfile(player / name, evidence / f"{player.name}-{name}")
    board_kit(kit, root / "board", protocol, prepare["fetch"])


def run_pair(root, board, group):
    if not __debug__:
        raise RuntimeError("Assertions are required to verify pinned controllers")
    protocol = read(HERE / "protocol.json")
    case = protocol["boards"][board]
    roles = case[group]
    evidence = root / "evidence"
    evidence.mkdir(parents=True)
    prepare_players(root, evidence, protocol, group)
    pack = run_path(str(LAST / "pack.py"))["pack"]
    failed = []
    for role in roles:
        player = root / role
        source = player / ("source" if role == "selected" else "installed")
        assert sha256((source / "falling_blocks.py").read_bytes()).hexdigest() == protocol["modules"][role]
        output = root / "games" / role
        run = subprocess.run([
            sys.executable, "-B", LAST / "play.py", source, root / "board",
            player / "sdcp-contest.ipynb", output, "--salt", case["salt"],
        ])
        if run.returncode:
            failed.append(role)
        if (output / "practice.json").exists():
            pack(output, evidence / f"{board}-{role}.tar.xz")
    if failed:
        raise RuntimeError(f"Failed first games: {failed}")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=lambda p: Path(p).resolve())
    cli.add_argument("board", choices=read(HERE / "protocol.json")["boards"])
    cli.add_argument("group", choices=("shift", "reference"))
    run_pair(**vars(cli.parse_args()))
