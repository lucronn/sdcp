"""Rebuild both installed players from the selected source and verify the test receipts."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from runpy import run_path
import subprocess
import sys
from tempfile import TemporaryDirectory
import tarfile

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
PARENT = BENCH / "falling-blocks/cleared-entry"
HOSTED = BENCH / "submission-output/public-roster/hosted-linux"


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def check_install(folder, source, pins):
    assert digest(folder / "sdcp-contest.ipynb") == pins["notebook"]
    assert digest(folder / "practice-source.tar.gz") == pins["source"]
    assert digest(source / "agent.py") == pins["agent"]
    assert sorted(p.name for p in source.glob("*.so")) == pins["native_helpers"]
    with tarfile.open(folder / "practice-source.tar.gz") as archive:
        for item in archive:
            if item.isfile():
                assert archive.extractfile(item).read() == (source / item.name).read_bytes(), item.name


def baseline(folder, source, kit, log):
    files = read(HOSTED / "inputs.json")["files"]
    assert len(files) == 102
    for name, expected in files.items():
        assert digest(kit / name) == expected, name
    pins = read(PARENT / "package.json")
    check_install(folder, source, pins)
    with TemporaryDirectory() as temp:
        rebuilt = Path(temp) / "rebuilt.ipynb"
        subprocess.run([sys.executable, "-B", "build_submission.py", rebuilt], cwd=source, check=True)
        assert digest(rebuilt) == pins["notebook"]
    with log.open("xb") as output:
        subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests"],
                       cwd=source, check=True, env=dict(os.environ, PYTHONPATH=str(kit)),
                       stdout=output, stderr=subprocess.STDOUT)
    assert re.search(r"^Ran 1088 tests? in .*\n\nOK\s*\Z", log.read_text(), re.M)


def build_trial(archive, kit, output):
    assert digest(archive) == read(PARENT / "package.json")["source"]
    build = run_path(str(BENCH / "flapping-gaps/court-and-opening/flap-window/build.py"))["build"]
    with TemporaryDirectory() as temp:
        work = Path(temp)
        with tarfile.open(archive) as package:
            package.extract("agent.py", work, filter="data")
        subprocess.run(["git", "apply", HERE / "board-clock.patch"], cwd=work, check=True)
        changes = {work / "agent.py": "agent.py", HERE / "test_board_clock.py": "tests/test_board_clock.py"}
        pin = build(archive, kit, output, base=PARENT, updates=changes)
    check_install(output, output / "installed", pin)
    return pin


def install(root):
    selected = root / "selected"
    kit = selected / "kit"
    stage = run_path(str(HOSTED / "prepare.py"))["stage"]
    stage(selected, notebook_release=read(PARENT / "selection.json"), keep_source_archive=True)
    run_path(str(BENCH / "four-in-a-row/build.py"))["install_helpers"](selected)
    baseline(selected, selected / "source", kit, root / "selected-tests.txt")
    trial = build_trial(selected / "practice-source.tar.gz", kit, root / "trial")
    assert trial == read(HERE / "package.json")
    print("Installed", trial, flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions to run the installation checks.")
    install(Path(sys.argv[1]).resolve())
