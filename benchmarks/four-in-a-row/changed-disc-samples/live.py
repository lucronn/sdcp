"""Play the selected and revised notebook independently against each original opponent."""
import argparse
import json
from hashlib import sha256
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
CASES = {
    "development": ("development-organizer", "2026-12-24", "columns-dec24", ("release", "trial")),
    "transfer": ("offline-organizer", "2027-03-02", "columns-mar02", ("trial", "release")),
}


def run(root, kits, source, books):
    pins = json.loads((HERE / "builds.json").read_bytes())
    for role, book in books.items():
        assert sha256(book.read_bytes()).hexdigest() == pins[role]["notebook"]
    for name, (kit, day, salt, order) in CASES.items():
        for role in order:
            output = root / f"{name}-{role}"
            command = [sys.executable, BENCH / "unfamiliar-paddle/play.py", source, kits / kit,
                       books[role], output, "columns", "--minutes", ".5", "--day", day, "--seed-salt", salt]
            with output.with_suffix(".log").open("x") as log:
                subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=True)
            with output.with_suffix(".json").open("x") as evidence:
                subprocess.run([sys.executable, HERE.parent / "review.py", output, name],
                               stdout=evidence, check=True)
            print(name, role, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("out", "kits", "source", "release", "trial"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    args.out.mkdir()
    run(args.out, args.kits, args.source, {"release": args.release, "trial": args.trial})
