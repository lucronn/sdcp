"""Re-score the published original cameras or play a new pair with the frozen candidates."""

import argparse
import json
import sys
import tarfile
from pathlib import Path
from runpy import run_path
from types import SimpleNamespace

from pilot import CASES, HERE, run

KEYBOARD = HERE.parent
BENCH = KEYBOARD.parents[1]


def read(path):
    return json.loads(path.read_bytes())


def reproduce(case, root, live=False):
    root.mkdir(parents=True, exist_ok=False)
    sys.path.insert(0, str(KEYBOARD))
    if live:
        from native import stage_players, stage_upstream

        selected, trial, kit, _ = stage_players(root, HERE, "test_bounded_fifteen.py")
        upstream = stage_upstream(root)
    else:
        selected = root / "selected"
        stage = run_path(
            str(BENCH / "submission-output/public-roster/hosted-linux/prepare.py")
        )["stage"]
        stage(selected, notebook_release=read(HERE / "release.json"))
        (selected / "installed").symlink_to(
            selected / "source", target_is_directory=True
        )
        kit = selected / "kit"
        trial = upstream = None
        evidence = read(HERE / "archives.json")
        fetch = run_path(
            str(BENCH / "maze-reserves/visible-charge/last-point/kaggle/records.py")
        )["require_asset"]
        (root / "cache").mkdir()
        file = fetch(
            root / "cache",
            evidence["release"],
            "mac-" + case + ".tar.gz",
            evidence["files"],
        )
        with tarfile.open(file) as record:
            record.extractall(root / "games", filter="data")
    run(
        SimpleNamespace(
            case=case,
            root=root,
            keyboard=KEYBOARD,
            selected=selected,
            trial=trial,
            kit=kit,
            upstream=upstream,
            recount=not live,
        )
    )
    actual = read(root / "evidence" / case / "result.json")
    if not live and actual != read(HERE / (case + ".json")):
        raise ValueError("Recounted first attempt differs from the published score")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("case", choices=CASES)
    cli.add_argument("root", type=lambda s: Path(s).resolve())
    cli.add_argument("--live", action="store_true")
    args = cli.parse_args()
    reproduce(**vars(args))
