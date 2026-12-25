"""Check the integrated notebook on the four official games and publish native camera archives."""
from argparse import ArgumentParser
from hashlib import sha256
import json
import os
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[2]
HOST = BENCH / "submission-output/public-roster/hosted-linux"
PADDLE = BENCH / "unfamiliar-paddle"
MOTION = PADDLE / "two-paddle-rally/at-wall/control-motion"


def read(path):
    return json.loads(path.read_bytes())


def archive(directory, target):
    return run_path(str(BENCH / "mixed-practice-roster/evidence.py"))["archive"](directory, target)


def camera_archive(games, output):
    with TemporaryDirectory(dir=output.parent) as scratch:
        area = Path(scratch)
        for mode in ("easy", "hard"):
            for role in ("selected", "memory", "trial"):
                name = mode + "-" + role
                shutil.copytree(games / name, area / name, copy_function=os.link,
                                ignore=shutil.ignore_patterns("opening", "notebook", "__pycache__"))
        if (games / "fresh.json").is_file():
            shutil.copyfile(games / "fresh.json", area / "fresh.json")
        return archive(area, output)


def stock(host, kit, package, current, previous, destination):
    book = package / "sdcp-contest.ipynb"
    identity = read(HERE / "package.json")
    if sha256(book.read_bytes()).hexdigest() != identity["notebook"]:
        raise ValueError("Notebook differs from the integrated release")
    ref = read(MOTION / "archives.json")["steady-" + host + "-stock.tar.gz"]
    if previous.stat().st_size != ref["bytes"] or sha256(previous.read_bytes()).hexdigest() != ref["sha256"]:
        raise ValueError("Previous circuit differs from the published camera")
    kit_files = read(HOST / "inputs.json")["files"]
    for name, expected in kit_files.items():
        if sha256((kit / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Changed organizer file {name}")
    verifier = run_path(str(HOST / "qualification.py"))
    with TemporaryDirectory() as scratch:
        restored = Path(scratch)
        with tarfile.open(previous) as packed:
            packed.extractall(restored, filter="data")
        prior = verifier["read_circuit"](restored / "current", read(HERE / "parents.json")["selected"]["notebook"])
        trial = verifier["read_circuit"](current / "current", identity["notebook"])
        games = verifier["compare_circuits"](prior, trial)
    saves = []
    if host == "ubuntu":
        saves = verifier["verify_saves"](current / "saves", identity, book, identity["native_helpers"])
    result = {"host": host, "passed": all(g["qualifies"] and g["matching_controls"] == 149
                            and g["matching_pictures"] == 149 for g in games.values()),
              "kit_files": len(kit_files), "save_layouts": saves, "games": games}
    destination.write_text(json.dumps(result, indent=2) + "\n")
    return result


def hosted(root, mode):
    root.mkdir()
    evidence = root / "evidence"
    evidence.mkdir()
    pins = read(HERE / "parents.json")
    stage = run_path(str(HOST / "prepare.py"))["stage"]
    for role, pin in pins.items():
        stage(root / role, notebook_release=pin, keep_source_archive=True)
    kit = root / "selected/kit"
    trial = root / "trial"
    subprocess.run([sys.executable, HERE / "build.py", root / "selected/practice-source.tar.gz",
                    root / "memory/practice-source.tar.gz", kit, trial], check=True)
    if read(trial / "package.json") != read(HERE / "package.json"):
        raise ValueError("The rebuilt Linux package differs from the frozen release")
    if mode == "fresh":
        games = root / "games"
        run = subprocess.run([sys.executable, HERE / "fresh.py", games, kit, root / "selected", root / "memory", trial])
        if (games / "fresh.json").exists():
            shutil.copyfile(games / "fresh.json", evidence / "ubuntu-fresh.json")
        if (games / "hard-selected/practice.json").is_file():
            camera_archive(games, evidence / "ubuntu-fresh.tar.gz")
        run.check_returncode()
    else:
        work = root / "stock"
        subprocess.run([sys.executable, PADDLE / "changed-outlines/rail-scanlines/stock.py", work,
                        "--kit", kit, "--candidate", trial, "--expected-notebook", read(HERE / "candidate.json")["notebook"],
                        "--saves"], check=True)
        name = "steady-ubuntu-stock.tar.gz"
        previous = root / name
        with urlopen("https://github.com/lucronn/sdcp/releases/download/paddle-key-feedback/" + name,
                     timeout=60) as response:
            previous.write_bytes(response.read())
        archive(work / "records", evidence / "ubuntu-stock.tar.gz")
        if not stock("ubuntu", kit, trial, work / "records", previous, evidence / "ubuntu-stock.json")["passed"]:
            raise SystemExit("Ubuntu standard-circuit requirements failed")


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("fresh", "stock"))
    p.add_argument("root", type=Path)
    a = p.parse_args()
    hosted(a.root.resolve(), a.mode)
