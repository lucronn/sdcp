"""Compare the Kaggle-returned notebook's ordinary four-game practice with the selected release."""

from argparse import ArgumentParser
import json
import os
from pathlib import Path
from runpy import run_path
import subprocess
import sys
import tarfile

from collect import HERE
from records import digest, require_asset, restore_notebook
from recheck_circuit import compare
from receipt_timing import compare_timing

BENCH = HERE.parents[4]
sys.path.insert(0, str(BENCH / "submission-output"))
from sync_notebook import fetch


def circuit(project, kit, work, assets, returned=None, *, study=HERE, original_manifest=None):
    work.mkdir(parents=True)
    assets.mkdir(parents=True, exist_ok=True)
    package = json.loads((study.parent / "package.json").read_bytes())
    hosted = json.loads((study / "hosted.json").read_bytes())
    natives = json.loads((study / "readers.json").read_bytes())
    tag = natives["release"]
    manifest = original_manifest or study.parent / "live-archives.json"
    meta = json.loads(manifest.read_bytes())
    book = work / "returned.ipynb"
    if returned is None:
        released = work / "selected.ipynb"
        released.write_bytes(fetch(f"https://github.com/lucronn/sdcp/releases/download/{tag}/sdcp-contest.ipynb"))
        restore_notebook(released, hosted, book)
    else:
        book.write_bytes(returned.read_bytes())
    if digest(book) != hosted["returned_sha256"]:
        raise ValueError("This is not the saved version's notebook")
    subprocess.run([sys.executable, project / "practice_notebook.py", book, work / "practice", "--official", kit,
                    "--games", "all", "--minutes", ".5", "--practice-date", "2026-07-23", "--hash-frames",
                    "--reuse-tool-catalog"], check=True, cwd=project, env={**os.environ, "GGA_PER_GAME_CAP_S": "900"})
    records = work / "records"
    retain = run_path(str(BENCH / "crate-pushing/goal-check/roster.py"))["retain_circuit"]
    retain(work / "practice", records / "current", hosted["returned_sha256"])
    original = require_asset(assets, tag, "mac-stock.tar.gz", meta["files"])
    baseline = work / "baseline"
    with tarfile.open(original) as archive:
        archive.extractall(baseline, filter="data")
    games = compare(package, hosted, baseline / "current", records / "current")
    (work / "stock.json").write_text(json.dumps(games, indent=2) + "\n")
    print(json.dumps(games, indent=2), flush=True)


def recheck(assets, work):
    first = json.loads((HERE / "mac-stock.json").read_bytes())
    original = json.loads((HERE.parent / "live-archives.json").read_bytes())["files"]
    release = json.loads((HERE.parent / "candidate.json").read_bytes())["release"]
    hosted = json.loads((HERE / "hosted.json").read_bytes())
    package = json.loads((HERE.parent / "package.json").read_bytes())
    if first["notebook"] != hosted["returned_sha256"]:
        raise ValueError("The recorded circuit belongs to a different saved version")
    work.mkdir(parents=True)
    assets.mkdir(parents=True, exist_ok=True)
    inputs = [("baseline", "mac-stock.tar.gz", original),
              ("saved", "mac-kaggle-v1-stock.tar.gz", first["archive"])]
    for role, name, pins in inputs:
        with tarfile.open(require_asset(assets, release, name, pins)) as archive:
            archive.extractall(work / role, filter="data")
    baseline, saved = work / "baseline/current", work / "saved/current"
    games = compare(package, hosted, baseline, saved)
    timing = {game: compare_timing(baseline / game, saved / game)
              for game, row in games.items() if row["matching_controls"] == 149}
    if games != first["games"] or timing != first["receipt_timing"]:
        raise ValueError("Published records did not reproduce the four-game comparison")
    print(json.dumps(games, indent=2))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    play = commands.add_parser("play")
    for name in ("project", "kit", "work", "assets"):
        play.add_argument(name, type=Path)
    play.add_argument("--returned-notebook", type=Path)
    restore = commands.add_parser("verify-records")
    restore.add_argument("assets", type=Path)
    restore.add_argument("work", type=Path)
    args = cli.parse_args()
    if args.command == "play":
        circuit(*(p.resolve() for p in (args.project, args.kit, args.work, args.assets)), args.returned_notebook)
    else:
        recheck(args.assets.resolve(), args.work.resolve())
