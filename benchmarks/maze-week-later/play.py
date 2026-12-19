"""Run the registered pairs sequentially with the ordinary organizer practice entry point."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent


def play(project, kit, selected, trial, output):
    spec = json.loads((HERE / "protocol.json").read_bytes())
    books = {"selected": selected.resolve(), "trial": trial.resolve()}
    output.mkdir()
    for pair in spec["dates"]:
        for role in pair["order"]:
            assert sha256(books[role].read_bytes()).hexdigest() == spec[role]
            name = pair["date"] + "-" + role
            run = output / name
            start = time.monotonic_ns()
            print(name, flush=True)
            with (output / (name + ".log")).open("x") as log:
                args = [sys.executable, str(project / "practice_notebook.py"),
                        str(books[role]), str(run), "--official", str(kit),
                        "--game", spec["game"], "--minutes", str(spec["minutes"]),
                        "--practice-date", pair["date"], *spec["practice_options"]]
                result = subprocess.run(args, stdout=log, stderr=subprocess.STDOUT)
            end = time.monotonic_ns()
            receipt = dict(role=role, date=pair["date"], notebook=spec[role],
                           start_ns=start, end_ns=end, exit=result.returncode)
            (output / (name + ".job.json")).write_text(json.dumps(receipt, indent=2) + "\n")
            result.check_returncode()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("project", "kit", "selected", "trial", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    play(*(p.resolve() for p in vars(args).values()))
