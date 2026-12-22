"""Rebuild both frozen players and compare their controls with the original turns."""

import argparse
import json
import subprocess
import sys
import tarfile
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory

from play import BENCH, HERE, ORDER


def compare(sdk):
    pins = json.loads((HERE / "frozen.json").read_bytes())
    materialize = run_path(str(BENCH / "card-pairs/picture-reuse/measure.py"))[
        "materialize"
    ]
    report = {}
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        for role, path in [
            ("incumbent", HERE.parent / "trial.ipynb"),
            ("trial", HERE / "trial.ipynb"),
        ]:
            materialize(path, pins[role], root / role)
        for name in ("calibration", *ORDER):
            group = "trial" if name == "calibration" else name.split("-")[0]
            game = root / name
            with tarfile.open(HERE / name / "game.tar.gz") as archive:
                archive.extractall(game, filter="data")
            subprocess.run(
                [
                    sys.executable,
                    HERE.parent / "replay.py",
                    "--worker",
                    game,
                    sdk,
                    root / group,
                ],
                check=True,
            )
            row = json.loads((game / "replayed.json").read_bytes())
            assert row["frames"] == 299
            report[name] = row
    return report


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("sdk", type=Path)
    cli.add_argument("--record", action="store_true")
    args = cli.parse_args()
    data = compare(args.sdk.resolve())
    path = HERE / "replays.json"
    if args.record:
        path.write_text(json.dumps(data, indent=2) + "\n")
    else:
        assert data == json.loads(path.read_bytes())
    print("Reproduced", sum(v["frames"] for v in data.values()), "decisions.")
