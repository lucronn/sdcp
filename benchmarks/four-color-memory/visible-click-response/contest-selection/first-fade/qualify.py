"""Retain both native camera pairs and compare the four official episodes with the previous release."""
from pathlib import Path
from hashlib import sha256
import json
import os
from runpy import run_path
import shutil
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[3]
HOST = BENCH / "submission-output/public-roster/hosted-linux"


def read(p):
    return json.loads(p.read_bytes())


def archive(root, dest):
    return run_path(str(BENCH / "mixed-practice-roster/evidence.py"))["archive"](root, dest)


def archive_fresh(root, dest):
    from fresh_trial import ORDER
    with TemporaryDirectory(dir=dest.parent) as scratch:
        camera = Path(scratch)
        for case, roles in ORDER.items():
            for role in roles:
                name = case + "-" + role
                if (root / name).is_dir():
                    shutil.copytree(root / name, camera / name, copy_function=os.link,
                                    ignore=shutil.ignore_patterns("notebook","opening","__pycache__"))
        archive(camera, dest)


def standard(host, work, kit, trial, evidence, previous=None, *, study=HERE, reference=HERE.parent):
    identity = read(study / "package.json")
    parent = read(reference / "release.json")
    command = [sys.executable, BENCH / "unfamiliar-paddle/changed-outlines/rail-scanlines/stock.py", work,
               "--kit", kit, "--candidate", trial, "--expected-notebook", identity["notebook"]]
    if host == "ubuntu":
        command.append("--saves")
    subprocess.run(command, check=True)
    archive(work / "records", evidence / (host + "-stock.tar.gz"))
    name = host + "-stock.tar.gz"
    meta = read(reference / "archives.json")[name]
    if previous is None:
        previous = work / "previous.tar.gz"
        with urlopen("https://github.com/lucronn/sdcp/releases/download/" + parent["release"] + "/" + name,
                     timeout=90) as stream:
            previous.write_bytes(stream.read())
    assert sha256(previous.read_bytes()).hexdigest() == meta["sha256"]
    files = read(HOST / "inputs.json")["files"]
    assert all(sha256((kit / name).read_bytes()).hexdigest() == pin for name,pin in files.items())
    checks = run_path(str(HOST / "qualification.py"))
    with TemporaryDirectory() as scratch:
        with tarfile.open(previous) as packed:
            packed.extractall(scratch,filter="data")
        a = checks["read_circuit"](Path(scratch) / "current", parent["notebook"])
        b = checks["read_circuit"](work / "records/current", identity["notebook"])
        games = checks["compare_circuits"](a,b)
    saves = (checks["verify_saves"](work / "records/saves", identity, trial / "sdcp-contest.ipynb",
                                    identity["native_helpers"]) if host == "ubuntu" else [])
    result = {"kit_files":len(files),"games":games,"save_layouts":saves,
              "passed":all(g["qualifies"] and g["matching_controls"] == g["matching_pictures"] == 149 for g in games.values())}
    (evidence / (host + "-stock.json")).write_text(json.dumps(result,indent=2) + "\n")
    if not result["passed"]:
        raise ValueError("Standard games differ")


def hosted(root, mode):
    evidence = root / "evidence"
    evidence.mkdir(parents=True)
    before, trial = root / "before", root / "trial"
    pin = read(HERE.parent / "release.json")
    run_path(str(HOST / "prepare.py"))["stage"](before, notebook_release=pin, keep_source_archive=True)
    kit = before / "kit"
    subprocess.run([sys.executable,HERE / "build.py",before / "practice-source.tar.gz",kit,trial],check=True)
    assert read(trial / "package.json") == read(HERE / "package.json")
    if mode == "stock":
        standard("ubuntu", root / "stock", kit, trial, evidence)
    else:
        games = root / "games"
        run = subprocess.run([sys.executable,HERE / "fresh_trial.py",games,kit,before,trial])
        archive_fresh(games,evidence / "ubuntu-fresh.tar.gz")
        if (games / "fresh.json").is_file():
            shutil.copyfile(games / "fresh.json", evidence / "ubuntu-fresh.json")
        run.check_returncode()


if __name__ == "__main__":
    mode, root = sys.argv[1:]
    if mode not in ("stock","fresh"):
        raise ValueError("Unknown comparison")
    hosted(Path(root).resolve(),mode)
