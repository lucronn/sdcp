"""Restore registered public originals and exercise the installed notebook on an Ubuntu host."""
from argparse import ArgumentParser
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from benchmark import benchmark, fidelity, HERE
from measure import read

BENCH = HERE.parents[1]


def save(path, result):
    path.write_text(json.dumps(result,separators=(",",":"))+"\n")


def install(root):
    from hashlib import sha256
    sys.path.insert(0,str(BENCH/"submission-output/public-roster/hosted-linux"))
    from prepare import stage
    before, after = root/"release",root/"trial"
    stage(before,notebook_release=read(BENCH/"first-person-maze/opening-bounds/stock-clock/inputs.json"))
    after.mkdir()
    (after/"kit").symlink_to(before/"kit",target_is_directory=True)
    shutil.copytree(before/"source",after/"source",ignore=shutil.ignore_patterns("__pycache__"))
    subprocess.run(["patch","-p1","-i",str(HERE/"reader.patch")],cwd=after/"source",check=True)
    shutil.copyfile(HERE/"test_scoreboard_columns.py",after/"source/tests/test_scoreboard_columns.py")
    subprocess.run([sys.executable,"build_submission.py",after/"sdcp-contest.ipynb"],cwd=after/"source",check=True)
    pins=read(HERE/"builds.json")
    for role in ("release","trial"):
        stage_dir=root/role
        book=stage_dir/"sdcp-contest.ipynb"
        if sha256(book.read_bytes()).hexdigest()!=pins[role]["notebook"]:
            raise ValueError(f"{role} notebook differs from registration")
        cell,=(c for c in read(book)["cells"] if c["id"]=="native-helpers")
        subprocess.run([sys.executable,"-c","".join(cell["source"])+"\nassert all(results.values())"],
                       cwd=stage_dir/"source",check=True)


def get_cameras(root):
    sys.path.insert(0,str(BENCH/"flight-closing"))
    from verify import fetch
    entries=read(HERE/"cameras.json")
    cache=root/"downloads"; cache.mkdir()
    games={}
    for board, entry in entries.items():
        archive=fetch(cache,entry["release"],entry["filename"],entry["sha256"])
        # The held-out captures have hardlinks across both arms, including on the board
        # where the challenger ran first. Extracting the whole archive preserves them.
        subprocess.run(["tar","-xf",archive,"-C",root],check=True)
        games[board]=root/entry["directory"]
    return games


def run(root):
    root.mkdir(parents=True)
    evidence=root/"evidence"; evidence.mkdir()
    install(root)
    games=get_cameras(root)
    report=fidelity(root,games)
    save(evidence/"fidelity.json",report)
    clocks=benchmark(root,games["february"])
    save(evidence/"timing.json",clocks)
    print(json.dumps(clocks["summary"],indent=2),flush=True)
    expected=read(HERE/"practice.json")["test_counts"]
    for role, count in zip(("release","trial"),expected,strict=True):
        logfile=evidence/(role+"-tests.log")
        with logfile.open("w") as log:
            subprocess.run([sys.executable,"-m","unittest","discover","-s","tests"],cwd=root/role/"source",
                           env={**os.environ,"PYTHONPATH":str(root/"release/kit")},stdout=log,stderr=log,check=True)
        text=logfile.read_text()
        if f"Ran {count} tests" not in text or not text.rstrip().endswith("OK") or "skipped" in text:
            raise ValueError(f"The {role} installed suite did not match registration")


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("root",type=Path)
    run(cli.parse_args().root.resolve())
