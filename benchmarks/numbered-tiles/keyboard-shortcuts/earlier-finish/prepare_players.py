"""Rebuild the selected package and the registered keyboard player."""
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[2]
PARENT = BENCH / "falling-blocks/cleared-entry"
PREP = run_path(str(BENCH / "cavebots/board-clock/prepare_players.py"))
read = PREP["read"]


def stage(root):
    selected = root / "selected"
    kit = selected / "kit"
    release = read(HERE / "release.json")
    assert release == read(PARENT / "selection.json")
    setup = run_path(str(PREP["HOSTED"] / "prepare.py"))
    setup["stage"](selected, notebook_release=release, keep_source_archive=True)
    run_path(str(BENCH / "four-in-a-row/build.py"))["install_helpers"](selected)
    (selected / "installed").symlink_to(selected / "source", target_is_directory=True)
    return selected, kit


def build(selected, kit, output):
    # Reuse the archive format, notebook rebuild and installed test checks.
    pack = run_path(str(BENCH / "flapping-gaps/court-and-opening/flap-window/build.py"))["build"]
    archive = selected / "practice-source.tar.gz"
    assert PREP["digest"](archive) == read(PARENT / "package.json")["source"]
    with TemporaryDirectory() as directory:
        temp = Path(directory)
        changes = {}
        with tarfile.open(archive) as package:
            for name in ("agent.py", "fifteen_walk.cpp"):
                package.extract(name, temp, filter="data")
                changes[temp / name] = name
        subprocess.run(["git", "apply", HERE / "planner.patch"], cwd=temp, check=True)
        changes[HERE / "test_earlier_finish.py"] = "tests/test_earlier_finish.py"
        pins = pack(archive, kit, output, base=PARENT, updates=changes)
    PREP["check_install"](output, output / "installed", pins)
    return pins


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    if not __debug__:
        parser.error("Run with assertions enabled")
    root = parser.parse_args().root.resolve()
    root.mkdir(parents=True, exist_ok=False)
    selected, kit = stage(root)
    PREP["baseline"](selected, selected / "installed", kit, root / "selected-tests.txt")
    trial = build(selected, kit, root / "candidate")
    assert trial == read(HERE / "package.json")
    assert read(HERE / "builds.json") == dict(selected=read(PARENT / "package.json"), trial=trial)
    sys.path.insert(0, str(HERE.parent))
    from native import stage_upstream

    stage_upstream(root)
    print("Both packages and the reference game verified", flush=True)
