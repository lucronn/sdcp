"""Play both public notebooks in the registered order on one anonymous Linux course."""
import argparse
import json
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
BENCH = STUDY.parents[1]
sys.path[:0] = [str(STUDY), str(BENCH / "submission-output/public-roster/hosted-linux")]
from archive import archive_group
from prepare import stage
from stage_game import CASES, stage_game


def play(case, root):
    evidence = root / "evidence"
    evidence.mkdir(parents=True)
    _, _, day, salt = CASES[case]
    order = ("trial", "release") if case == "fresh" else ("release", "trial")
    pins = {"trial": HERE / "release.json", "release": STUDY / "release.json"}
    schedule = []
    sdk = root / "kit"
    for role in order:
        install = root / role
        stage(install, notebook_release=json.loads(pins[role].read_bytes()))
        if not sdk.exists():
            stage_game(case, install / "kit", sdk)
        shutil.copyfile(install / "stage.json", evidence / (role + "-stage.json"))
        game = f"{case}-{role}"
        start = time.monotonic_ns()
        with (evidence / (game + ".log")).open("x") as log:
            subprocess.run([sys.executable, BENCH / "unfamiliar-paddle/play.py", install / "source",
                            sdk, install / "sdcp-contest.ipynb", root / game, "memory",
                            "--day", day, "--seed-salt", salt, "--minutes", ".5"],
                           check=True, stdout=log, stderr=subprocess.STDOUT)
        schedule.append({"role": role, "start_ns": start, "end_ns": time.monotonic_ns()})
    archive_group(root, evidence / (case + ".tar.xz"), [f"{case}-{role}" for role in order])
    (evidence / "host.json").write_text(json.dumps(
        {"platform": platform.platform(), "python": sys.version, "schedule": schedule}, indent=2) + "\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("case", choices=("fresh", "transfer"))
    cli.add_argument("root", type=Path)
    args = cli.parse_args()
    play(args.case, args.root.resolve())
