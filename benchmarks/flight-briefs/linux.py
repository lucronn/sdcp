"""Rebuild the frozen notebook and play both sides of the second anonymous flight on Linux."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile

from prepare import withhold

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
def linux(root, crossing=False):
    subprocess.run([sys.executable, BENCH / "submission-output/public-roster/hosted-linux/prepare.py",
                    root / "organizer"], check=True)
    kit = root / "organizer/kit"
    if crossing:
        study = BENCH / "flight-crossing"
        prior = HERE / "trial.ipynb"
        prior_role = "release"
        settings = ["--published", "--minutes", "1", "--seed-salt", "crossing-court-b"]
    else:
        withhold(kit, json.loads((kit / "games.json").read_bytes()), "B")
        study = HERE
        prior = BENCH / "pictured-minefield/pennant-portability/trial.ipynb"
        prior_role = "prior"
        settings = ["--seed-salt", "pictured-flight-second-departure"]
    pins = json.loads((study / "identity.json").read_bytes())
    package = study / "practice-source.tar.gz"
    assert sha256(package.read_bytes()).hexdigest() == pins["trial_source"]
    source = root / "entrant"
    with tarfile.open(package) as archive:
        archive.extractall(source, filter="data")
    trial = source / "sdcp-contest.ipynb"
    subprocess.run([sys.executable, "build_submission.py", trial], cwd=source, check=True)
    assert sha256(trial.read_bytes()).hexdigest() == pins["trial"]
    assert sha256(prior.read_bytes()).hexdigest() == pins[prior_role]
    sys.path.insert(0, str(BENCH / "animated-number-merge"))
    from pack_game import pack
    for role, book in (("trial", trial), ("release", prior)):
        output = root / ("B-" + role)
        subprocess.run([sys.executable, BENCH / "unfamiliar-paddle/play.py", source, kit, book, output,
                        "asteroid_capitalist", "--day", "2026-07-23", *settings], check=True)
        dest = root / "captures" / output.name
        dest.mkdir(parents=True)
        pack(output, dest, dest / "game.tar.gz", sha256(book.read_bytes()).hexdigest())
        episode = json.loads((output / "practice.json").read_bytes())
        print(role, episode["practice_score"], episode["steps"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("--crossing", action="store_true", help="Play the public blue-wave comparison")
    args = parser.parse_args()
    linux(args.work.resolve(), args.crossing)
