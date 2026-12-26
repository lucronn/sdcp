"""Run the same pinned Fifteen game in portrait and landscape through the organizer."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
FIXTURE = run_path(str(HERE.parent / "arrow-direction/play.py"))
# columns, rows, shuffle, keyboard convention, game seconds
CASES = {"development": (3,4,481926,"tile",12), "portrait": (3,4,619273,"tile",40),
         "landscape": (4,3,832741,"gap",40), "square": (3,3,418937,"tile",20)}


def play(root, upstream, sdk, package, case, role, *, cases=CASES, study=HERE):
    cols, rows, seed, preference, clock = cases[case]
    reference = role == "reference"
    if reference:
        clock = 2
    folder = root / f"{case}-{role}"
    folder.mkdir(parents=True)
    kit = FIXTURE["prepare"](folder, upstream, sdk, cols, preference, reference, seed=seed, height=rows)
    book = package / "sdcp-contest.ipynb"
    pin_file = study / ("builds.json" if role == "trial" else "release.json")
    pin = json.loads(pin_file.read_bytes())
    expected = (pin["trial"] if role == "trial" else pin)["notebook"]
    if sha256(book.read_bytes()).hexdigest() != expected:
        raise ValueError("Supplied notebook differs from the frozen release")
    with (folder / "practice.log").open("x") as log:
        subprocess.run([sys.executable, FIXTURE["RECORDER"], package/"installed", kit, book, folder/"game", "board",
                        "--minutes", str(clock / 60), "--day", "2031-07-09", "--seed-salt", "twelve-tiles"],
                       stdout=log, stderr=subprocess.STDOUT, check=True)
    if json.loads((folder / "game/notebook/listening.json").read_bytes())["notebook_sha256"] != expected:
        raise ValueError("Organizer loaded a different notebook")
    print(folder.name, expected[:12], flush=True)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("root", "upstream", "sdk", "package"):
        parser.add_argument(name, type=lambda p: Path(p).resolve())
    parser.add_argument("case", choices=CASES)
    parser.add_argument("role", choices=("selected", "trial", "reference"))
    a = parser.parse_args()
    play(a.root, a.upstream, a.sdk, a.package, a.case, a.role)
