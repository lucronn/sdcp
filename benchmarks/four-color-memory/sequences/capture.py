"""Rebuild both public notebooks, then play one seed pair or the stock circuit."""
from argparse import ArgumentParser
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
sys.path.insert(0, str(BENCH / "racing-health/steering-timeline"))
from run import DOWNLOAD, digest, prepare, read
sys.path.insert(0,str(HERE.parent))
from stage import stage

SOURCE = "76641007a9f58582a71d298cb86864ea3018223db7631cec4059ac5aa7c10a1f"
PARENT = DOWNLOAD + "flight-player-manual/"
CASES = read(HERE / "cases.json")
IDS = read(HERE / "builds.json")
TESTS = (567, 575)


def build(root):
    return prepare(root, source_url=PARENT+"practice-source.tar.gz", source_sha=SOURCE,
                   book_url=PARENT+"sdcp-contest.ipynb", study_dir=HERE, patch_file="sequence.patch",
                   test_file="test_flash_sequence.py", test_name="test_flash_sequence.py", test_counts=TESTS)


def capture(root, case):
    assert platform.system() == "Linux" and platform.machine() == "x86_64"
    pins = build(root)
    kit = root/"kit"
    first = "release"
    if case != "stock":
        stage(kit, root/"wheel-kit", pad_start=True)
        kit = root/"wheel-kit"
        first = CASES[case]["first"]
    schedule = []
    for role in (first, "release" if first=="trial" else "trial"):
        source, book, output = root/role, root/(role+".ipynb"), root/(case+"-"+role)
        if case == "stock":
            cmd = ["practice_notebook.py",book,output,"--official",kit,"--games","all","--minutes",".5",
                   "--practice-date","2026-07-23","--reuse-tool-catalog","--hash-frames"]
        else:
            entry = CASES[case]
            cmd = [BENCH/"unfamiliar-paddle/play.py",source,kit,book,output,"wheel","--minutes",".5",
                   "--day",entry["day"],"--seed-salt",entry["salt"]]
        started = time.monotonic_ns()
        with (root/(role+"-game.log")).open("x") as log:
            subprocess.run([sys.executable,*cmd],cwd=source,check=True,stdout=log,stderr=subprocess.STDOUT,
                           env={**os.environ,"PYTHONPATH":str(kit)})
        schedule.append(dict(role=role,start=started,end=time.monotonic_ns()))
    assert all(digest(root/"kit"/n)==h for n,h in pins["files"].items())
    if case!="stock":
        assert all(digest(kit/n)==h for n,h in pins["files"].items() if n.startswith(("gga/","kaggle_evaluation/")))
    host=dict(case=case,arch=platform.machine(),os=platform.system(),kit=pins["commit"],files=len(pins["files"]),
              source=SOURCE,notebooks=IDS,run=os.environ["GITHUB_RUN_ID"],revision=os.environ["GITHUB_SHA"],schedule=schedule)
    (root/"host.json").write_text(json.dumps(host,indent=2)+"\n")


if __name__ == "__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("root",type=Path)
    cli.add_argument("case",choices=(*CASES,"stock"))
    a=cli.parse_args()
    capture(a.root.resolve(),a.case)
