"""Run the frozen CPU comparison or one pair of fresh native organizer games."""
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
from run import DOWNLOAD, digest, prepare, read, unpack
sys.path.insert(0, str(HERE.parent))
from stage import stage

TAG = DOWNLOAD + "pictured-flash-sequences/"
SOURCE = "13d69a1229c2b5961479819214563b071c24b62b0a9fb27fb7180ccc5899441d"
IDS = read(HERE / "builds.json")
TESTS = (575, 579)
DAY, SALT = "2027-03-16", "quiet-lights-march16"


def build(root):
    pins = prepare(root, source_url=TAG+"practice-source.tar.gz", source_sha=SOURCE,
                   book_url=TAG+"sdcp-contest.ipynb", study_dir=HERE, patch_file="reuse.patch",
                   test_file="test_reused_flash_pictures.py", test_name="test_reused_flash_pictures.py", test_counts=TESTS)
    for role in IDS:
        assert digest(root/role/"flash_sequence.py") == IDS[role]["flash_sequence"]
    return pins


def profile_archives(root):
    archives = read(HERE.parent / "sequences/archive.json")["games"]
    traces = root / "measurements"
    traces.mkdir()
    order = []
    for idx, case in enumerate("abc"):
        destination = root / ("board-" + case)
        unpack(archives[case], destination)
        episode = destination / (case + "-trial")
        for i in range(10):
            roles = ("release", "trial") if (idx+i) % 2 == 0 else ("trial", "release")
            for role in roles:
                name = f"{case}-{i}-{role}"
                command = [sys.executable, HERE/"replay_cpu.py", root/role, root/"kit", episode, traces/(name+".json")]
                if i == 0:
                    command.append("--trace")
                subprocess.run(command, check=True)
                order.append(name)
    (traces/"order.json").write_text(json.dumps(order, indent=2)+"\n")


def play(root, case):
    kit = root/"kit"
    if case == "fresh":
        stage(kit, root/"wheel-kit", pad_start=True)
        kit = root/"wheel-kit"
    roles = ("trial", "release") if case == "fresh" else ("release", "trial")
    for role in roles:
        source, book, output = root/role, root/(role+".ipynb"), root/(case+"-"+role)
        if case == "fresh":
            command = [BENCH/"unfamiliar-paddle/play.py", source, kit, book, output, "wheel",
                       "--minutes", ".5", "--day", DAY, "--seed-salt", SALT]
        else:
            command = ["practice_notebook.py", book, output, "--official", kit, "--games", "all",
                       "--minutes", ".5", "--practice-date", "2026-07-23", "--reuse-tool-catalog", "--hash-frames"]
        with (root/(role+"-game.log")).open("x") as log:
            subprocess.run([sys.executable, *command], cwd=source, check=True, stdout=log, stderr=subprocess.STDOUT,
                           env={**os.environ, "PYTHONPATH":str(kit)})


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("case", choices=("cpu", "fresh", "stock"))
    args = cli.parse_args()
    root = args.root.resolve()
    assert platform.system() == "Linux" and platform.machine() == "x86_64"
    pins = build(root)
    start = time.monotonic()
    if args.case == "cpu":
        profile_archives(root)
    else:
        play(root, args.case)
    assert all(digest(root/"kit"/name) == value for name, value in pins["files"].items())
    host = dict(case=args.case, os=platform.system(), arch=platform.machine(), python=platform.python_version(),
                kit=pins["commit"], notebooks=IDS, run=os.environ["GITHUB_RUN_ID"], revision=os.environ["GITHUB_SHA"],
                elapsed_s=time.monotonic()-start)
    (root/"host.json").write_text(json.dumps(host,indent=2)+"\n")
