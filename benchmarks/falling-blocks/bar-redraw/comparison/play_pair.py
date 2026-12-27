"""Rebuild both public downloads and keep the first game from each one."""
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from build_player import BENCH, digest, read

sys.path.insert(0, str(HERE.parents[1] / "entry-frame"))
from ubuntu import HOST, LAST, board_kit


def play(root, case):
    protocol = read(HERE / "protocol.json")
    board = protocol["boards"][case]
    evidence = root / "evidence"
    evidence.mkdir(parents=True)
    loader = run_path(str(HOST / "prepare.py"))
    pack = run_path(str(LAST / "pack.py"))["pack"]
    for role, folder, file in (("selected", HERE.parents[1] / "cleared-entry", "selection.json"),
                               ("trial", HERE.parent, "candidate.json")):
        pin = read(folder / file)
        package = read(folder / "package.json")
        assert pin["release"] == folder.name == protocol[role]
        assert all(pin[k] == package[k] for k in ("notebook", "source"))
        path = root / role
        loader["stage"](path, notebook_release=pin)
        stage = read(path / "stage.json")
        assert stage["verified_files"] == 102 and stage["agent"] == package["agent"]
        assert digest(path / "source/falling_blocks.py") == protocol["modules"][role]
        shutil.copyfile(path / "stage.json", evidence / f"{role}.json")

    board_kit(root / "selected/kit", root / "board", protocol, loader["fetch"])
    failed = []
    for role in board["order"]:
        path = root / role
        output = root / "games" / role
        result = subprocess.run([
            sys.executable, "-B", LAST / "play.py", path / "source", root / "board",
            path / "sdcp-contest.ipynb", output, "--salt", board["salt"],
        ])
        if result.returncode:
            failed.append(role)
        if (output / "practice.json").exists():
            pack(output, evidence / f"{case}-{role}.tar.xz")
    if failed:
        raise RuntimeError(f"First attempts failed for {failed}")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("case", choices=read(HERE / "protocol.json")["boards"])
    if not __debug__:
        parser.error("Use assertions to check both downloads")
    play(**vars(parser.parse_args()))
