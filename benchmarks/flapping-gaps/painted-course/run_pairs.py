"""Play the frozen notebooks in the registered order, keeping all original cameras."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
PLAYER = HERE.parents[1] / "unfamiliar-paddle/play.py"
CASES = [
    ("april1", "2031-04-01", "painted-course-dev-v1", "kit-start", ("selected", "candidate")),
    ("april8", "2031-04-08", "painted-course-april8-v1", "kit-april8", ("candidate", "selected")),
    ("april19", "2031-04-19", "painted-course-april19-v1", "kit-april19", ("selected", "candidate")),
]


def run(root, selected, candidate):
    packages = {"selected": selected, "candidate": candidate}
    pins = json.loads((HERE / "players.json").read_bytes())
    for role, path in packages.items():
        if sha256((path/"sdcp-contest.ipynb").read_bytes()).hexdigest() != pins[role]:
            raise ValueError(f"Unexpected notebook for {role}")
    for name, day, salt, fixture, order in CASES:
        reference = None
        for role in order:
            path = root / ("start-baseline" if (name,role)==("april1","selected") else f"{name}-{role}")
            if not path.exists():
                args = [sys.executable, PLAYER, selected/"installed", root/fixture,
                        packages[role]/"sdcp-contest.ipynb", path, "course", "--day", day,
                        "--minutes", ".5", "--seed-salt", salt]
                if reference is not None:
                    args.extend(["--reuse-camera", reference])
                with path.with_suffix(".log").open("x") as log:
                    subprocess.run(args, check=True, stdout=log, stderr=subprocess.STDOUT)
            receipt = json.loads((path/"practice.json").read_bytes())
            if (receipt["notebook_sha256"] != pins[role] or receipt["practice_date"] != day
                    or receipt["practice_seed_salt"] != salt or receipt["game_s"] != 30):
                raise ValueError(f"Wrong participant or clock in {path}")
            reference = path / "pictures"
            print(name,role,receipt["steps"],flush=True)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
