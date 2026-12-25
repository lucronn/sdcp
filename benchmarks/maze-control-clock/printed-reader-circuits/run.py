"""Run the registered Mac stock circuits through a single frozen practice launcher."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
from runpy import run_path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
CANDIDATE = BENCH / "four-color-memory/flash-format/independent-modes/printed-buttons/stable-spelling/desktop-reader/prepared/short-lines/paired-views/label-regions"
SELECTED = BENCH / "four-color-memory/four-sampled-colors/recurring-readings"
KIT = BENCH / "submission-output/public-roster/hosted-linux/inputs.json"
ORDER = (("a-selected", SELECTED), ("a-candidate", CANDIDATE), ("b-candidate", CANDIDATE), ("b-selected", SELECTED))


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def run(root, previous, candidate, kit, launcher):
    root.mkdir(parents=True, exist_ok=False)
    packages = {SELECTED: previous, CANDIDATE: candidate}
    pins = read(KIT)
    assert len(pins["files"]) == 102
    for path, expected in pins["files"].items():
        assert digest(kit / path) == expected, path
    for study, package in packages.items():
        release = read(study / "release.json")
        stage = read(package / "stage.json")
        assert all(stage[k] == release[k] for k in ("source","notebook"))
        assert stage["sdk_commit"] == pins["commit"] and stage["verified_files"] == len(pins["files"])
        assert digest(package / "sdcp-contest.ipynb") == digest(package / "rebuilt.ipynb") == release["notebook"]
        assert digest(launcher / "practice_notebook.py") == digest(package / "source/practice_notebook.py")
    assert all(digest(path) == digest(candidate / "source" / path.name) for path in launcher.glob("*.py"))
    machine = dict(platform=platform.platform(), processor=platform.machine(), python=sys.version,
                   kit=pins["commit"], launcher=digest(launcher / "practice_notebook.py"), order=[k for k,_ in ORDER])
    (root / "machine.json").write_text(json.dumps(machine, indent=2) + "\n")
    retain = run_path(str(BENCH / "crate-pushing/goal-check/roster.py"))["retain_circuit"]
    archive = run_path(str(BENCH / "mixed-practice-roster/evidence.py"))["archive"]
    for name, study in ORDER:
        print("Starting", name, flush=True)
        book = packages[study] / "sdcp-contest.ipynb"
        case = root / name
        with (root / (name + ".log")).open("wb") as output:
            subprocess.run([sys.executable, launcher / "practice_notebook.py", book, case,
                            "--official", kit, "--games","all","--minutes",".5","--practice-date","2026-07-23",
                            "--reuse-tool-catalog","--hash-frames"], cwd=launcher, stdout=output,
                           stderr=subprocess.STDOUT, check=True)
        retained = root / "records" / name
        retain(case, retained / "current", digest(book))
        archive(retained, root / (name + ".tar.gz"))
        print("Retained", name, flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ("root", "selected", "candidate", "kit", "launcher"):
        cli.add_argument(arg, type=Path)
    args = cli.parse_args()
    run(*(getattr(args, k).resolve() for k in ("root","selected","candidate","kit","launcher")))
