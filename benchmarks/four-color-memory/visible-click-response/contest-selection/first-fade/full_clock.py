"""Run one pinned notebook through an entire Hard game at the organizer's ten-minute clock."""
from pathlib import Path
from runpy import run_path
import json
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[3]
from fresh_trial import cache, stage
from qualify import archive


def main(role, root):
    pin = HERE.parent / "release.json" if role == "before" else HERE / "release.json"
    if role not in ("before","after"):
        raise ValueError("Unknown contestant")
    selected = json.loads(pin.read_bytes())
    package = root / role
    run_path(str(BENCH/"submission-output/public-roster/hosted-linux/prepare.py"))["stage"](package,notebook_release=selected)
    sdk, kit, offline = package / "kit", root / "board", root / "offline"
    cache(offline)
    stage("hard",sdk,kit,offline,viewport=[1512,982])
    evidence = root / "evidence"
    evidence.mkdir()
    game = root / "game"
    with (evidence / "game.log").open("wb") as log:
        run = subprocess.run([sys.executable,BENCH / "unfamiliar-paddle/play.py",package / "source",kit,
                              package / "sdcp-contest.ipynb",game,"memory","--minutes","10",
                              "--day","2029-03-27","--seed-salt","first-fade-full-clock"],stdout=log,stderr=subprocess.STDOUT)
    if game.is_dir():
        archive(game,evidence / ("hard-full-" + role + ".tar.gz"))
    run.check_returncode()
    data=json.loads((game/"practice.json").read_bytes())
    if data["notebook_sha256"] != selected["notebook"] or data["minutes"] != 10:
        raise ValueError("Game identity differs from the registered ten-minute trial")
    (evidence / "practice.json").write_text(json.dumps(data,indent=2)+"\n")


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]).resolve())
