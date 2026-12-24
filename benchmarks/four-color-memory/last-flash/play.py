"""Play the two frozen notebooks in their registered order on the original Simon game."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]


def read(path):
    return json.loads(path.read_bytes())


def play(case, source, kit, notebooks, games):
    case_info = read(HERE / "cases.json")[case]
    builds = read(HERE / "builds.json")
    registry = read(kit / "games.json")
    brief = registry["games"]["wheel"]
    assert registry["default_viewport"] == [720, 720] and not brief["published"]
    assert (
        brief["controls"]
        == "Click the yellow pad to begin. Click the colored pads in the order they flashed."
    )
    for name, expected in read(
        BENCH / "submission-output/public-roster/hosted-linux/inputs.json"
    )["files"].items():
        if name.startswith(("gga/", "kaggle_evaluation/")):
            assert sha256((kit / name).read_bytes()).hexdigest() == expected
    dest = games / case
    dest.mkdir(parents=True, exist_ok=False)
    schedule = []
    for role in (
        case_info["first"],
        "release" if case_info["first"] == "trial" else "trial",
    ):
        notebook = notebooks / (role + ".ipynb")
        assert sha256(notebook.read_bytes()).hexdigest() == builds[role]["notebook"]
        cmd = [
            sys.executable,
            BENCH / "unfamiliar-paddle/play.py",
            source,
            kit,
            notebook,
            dest / role,
            "wheel",
            "--minutes",
            "1",
            "--day",
            case_info["day"],
            "--seed-salt",
            case_info["salt"],
        ]
        start = time.monotonic_ns()
        with (dest / (role + ".log")).open("x") as log:
            subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, check=True)
        schedule.append(dict(role=role, start_ns=start, end_ns=time.monotonic_ns()))
        (dest / "schedule.json").write_text(json.dumps(schedule, indent=2) + "\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("case", choices=read(HERE / "cases.json"))
    for name in ("source", "kit", "notebooks", "games"):
        cli.add_argument(name, type=lambda x: Path(x).resolve())
    args = cli.parse_args()
    play(args.case, args.source, args.kit, args.notebooks, args.games)
