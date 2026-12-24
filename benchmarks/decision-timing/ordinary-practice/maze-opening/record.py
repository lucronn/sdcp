"""Record fresh ordinary and timed starts with the same downloaded maze notebook."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[2]
STOCK = BENCH / "flight-closing/stock-clock"
DATES = {"june": "2028-06-13", "december": "2028-12-04", "march": "2029-03-09"}
EARLY_DATES = {"august": "2028-08-02", "january": "2029-01-18", "may": "2029-05-27", "july": "2029-07-21"}
MAZE = BENCH / "maze-control-clock/last-stairs/current-notebook"
sys.path.insert(0, str(MAZE))
from pack_pair import pack_pair
sys.path.insert(0, str(BENCH / "submission-output/public-roster/hosted-linux"))
from prepare import stage as stage_notebook


def read(path):
    return json.loads(path.read_bytes())


def play(stage, output, *, early_readers=False):
    pin = read(MAZE / "release.json")
    if not stage.exists():
        stage_notebook(stage, notebook_release=pin)
    if (sha256((stage / "sdcp-contest.ipynb").read_bytes()).hexdigest() != pin["notebook"]
            or read(stage / "stage.json")["verified_files"] != 102):
        raise ValueError("Expected the selected notebook and 102 pinned organizer files")
    output.mkdir(parents=True)
    trial = stage
    if early_readers:
        from candidate import build
        trial = output / "candidate"
        if build(stage, trial) != read(HERE / "candidate.json"):
            raise ValueError("Early-reader notebook differs from the frozen candidate")
    games = output / "games"
    games.mkdir()
    dates = EARLY_DATES if early_readers else DATES
    for index, (board, day) in enumerate(dates.items()):
        order = ("released", "trial")
        if (index % 2 == 1) != (platform.system() == "Linux"):
            order = tuple(reversed(order))
        for role in order:
            folder = games / f"{board}-{role}"
            player = trial if role == "trial" else stage
            cmd = [sys.executable, "-u", STOCK / "capture.py", player, folder, "--minutes", ".2",
                   "--game", "blarglike", "--practice-date", day]
            timed = board != "july" if early_readers else role == "trial"
            if timed:
                cmd.append("--profile-decisions")
            log = output / f"{board}-{role}.log"
            with log.open("w") as file:
                proc = subprocess.run(cmd, stdout=file, stderr=subprocess.STDOUT)
            if proc.returncode:
                raise RuntimeError(f"{board} {role} exited {proc.returncode}. See {log}")
        archive = output / f"{platform.system().lower()}-{board}.tar.zst"
        report = pack_pair(games, board, archive)
        (output / (board + "-archive.json")).write_text(json.dumps(report, indent=2) + "\n")
        print(board, *order, report["compressed_bytes"], flush=True)
    info = {"os": platform.system(), "version": platform.release(), "machine": platform.machine(),
            "notebook": pin["notebook"], "stage": read(stage / "stage.json")}
    if early_readers:
        info["candidate"] = read(HERE / "candidate.json")
    (output / "host.json").write_text(json.dumps(info, indent=2) + "\n")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("stage", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--early-readers", action="store_true")
    a = cli.parse_args()
    play(a.stage.resolve(), a.output.resolve(), early_readers=a.early_readers)
