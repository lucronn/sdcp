"""Run the registered public flight through the ordinary organizer camera and controls."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
SALTS = {"d": "closing-clearance-d", "g":"shield-coast-g", "h":"shield-coast-h"}
SECONDS = 85
GAME = "asteroid_capitalist"


def read(path):
    return json.loads(path.read_bytes())


def play(live, case, role, package, kit):
    expected = read(HERE / "release.json")["notebook"] if role == "selected" else read(HERE / "builds.json")["trial"]["notebook"]
    play_registered(live, case, role, package, kit, expected, SALTS[case])


def play_registered(live, case, role, package, kit, expected, salt):
    dest = live / f"{case}-{role}"
    book = package / "sdcp-contest.ipynb"
    if sha256(book.read_bytes()).hexdigest() != expected:
        raise ValueError("Notebook differs from the registered participant.")
    live.mkdir(exist_ok=True, parents=True)
    cmd = [sys.executable, BENCH / "unfamiliar-paddle/play.py", package / "installed", kit, book, dest, GAME,
           "--minutes", str(SECONDS / 60), "--day", "2026-12-22", "--seed-salt", salt, "--published"]
    other = live / (case + ("-selected" if role == "trial" else "-trial"))
    if (other / "practice.json").is_file():
        cmd.extend(("--reuse-camera", other / "pictures"))
    with (live / f"{case}-{role}.log").open("x") as log:
        subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, check=True)
    if read(dest / "practice.json")["notebook_sha256"] != expected:
        raise ValueError("The organizer loaded a different notebook.")


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for name in ("live", "package", "kit"):
        p.add_argument(name,type=lambda s:Path(s).resolve())
    p.add_argument("case",choices=SALTS)
    p.add_argument("role",choices=("selected","trial"))
    a=p.parse_args()
    play(a.live,a.case,a.role,a.package,a.kit)
