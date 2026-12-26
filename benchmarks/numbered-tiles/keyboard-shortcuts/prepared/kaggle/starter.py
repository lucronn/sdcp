"""Run the saved notebook on the four unmodified public starter games and check their execution receipts."""

from argparse import ArgumentParser
import json
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
PREPARED = HERE.parent
BENCH = PREPARED.parents[2]
KAGGLE = BENCH / "maze-reserves/visible-charge/last-point/reduced-camera/kaggle"
sys.path.insert(0, str(KAGGLE))
from stock_circuit import circuit, compare_timing


def read(file):
    return json.loads(file.read_bytes())


def play(project, kit, work, assets, notebook):
    circuit(
        project, kit, work, assets, notebook, study=HERE, original_manifest=PREPARED / "archives.json"
    )
    games = read(work / "stock.json")
    times = {
        game: compare_timing(work / "baseline/current" / game, work / "records/current" / game)
        for game in games
    }
    pack = run_path(str(BENCH / "mixed-practice-roster/evidence.py"))["archive"]
    archive = work / "mac-kaggle-v1-stock.tar.gz"
    pack(work / "records", archive)
    result = {
        "returned_notebook": read(HERE / "hosted.json")["returned_sha256"],
        "games": games,
        "timing": times,
    }
    (work / "checked.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("project", "kit", "work", "cache"):
        cli.add_argument(field, type=Path)
    cli.add_argument("--returned-notebook", type=Path)
    a = cli.parse_args()
    play(a.project.resolve(), a.kit.resolve(), a.work.resolve(), a.cache.resolve(), a.returned_notebook)
