"""Run the version downloaded from Kaggle using the stock practice and camera recorders."""

from argparse import ArgumentParser
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[3]
STOCK = BENCH / "unfamiliar-paddle/changed-outlines/rail-scanlines/stock.py"
CAMERA = BENCH / "maze-flower-approach/shared-arrow/ten-minutes"
sys.path.insert(0, str(BENCH / "submission-output/kaggle-save"))
from recheck_circuit import verify_notebooks


def verify_save(original, fetched, *, package_file=HERE.parent / "package.json"):
    package = json.loads(package_file.read_bytes())
    hosted = json.loads((fetched / "hosted.json").read_bytes())
    book = fetched / "returned.ipynb"
    source = original / "practice-source.tar.gz"
    verify_notebooks(original / "sdcp-contest.ipynb", book, package, hosted)
    if (hosted["status"] != "COMPLETE" or not hosted["is_private"] or hosted["enable_internet"]
            or hosted["enable_gpu"] or hosted["enable_tpu"]
            or hosted["competition_sources"] != ["generalist-gaming-agent"]
            or sorted(hosted["compiled_helpers_in_output"]) != sorted(package["native_helpers"])
            or hosted["output"]["rows"] != [{"game_id": "placeholder", "score": 0.0}]
            or sha256((fetched / "submission.parquet").read_bytes()).hexdigest() != hosted["output"]["sha256"]
            or sha256(source.read_bytes()).hexdigest() != package["source"]):
        raise ValueError("Hosted run or immutable release differs from the selected package")
    return package, hosted


def install(original, fetched, work):
    package, hosted = verify_save(original, fetched)
    target = work / "package"
    target.mkdir(parents=True)
    shutil.copyfile(fetched / "returned.ipynb", target / "sdcp-contest.ipynb")
    shutil.copyfile(original / "practice-source.tar.gz", target / "practice-source.tar.gz")
    (target / "installed").symlink_to(original / "installed", target_is_directory=True)
    package["notebook"] = hosted["returned_sha256"]
    (target / "package.json").write_text(json.dumps(package, indent=2)+"\n")
    return target, package


def stock_clock(target, pin, kit, work):
    # The public roster command first verifies the 102 organizer inputs. It plays all
    # four games with one notebook listener and retains the original control ledgers.
    subprocess.run([sys.executable, STOCK, work / "stock", "--candidate", target, "--kit", kit,
                    "--expected-notebook", pin["notebook"]], check=True)


def maze_clock(target, pin, kit, work, seconds):
    sys.path.insert(0, str(CAMERA))
    play = run_path(str(CAMERA / "play.py"))["play"]
    play("trial", target, kit, work / "maze", pins=pin, board_date=date(2035, 11, 12), seconds=seconds)


def run(original, fetched, kit, work):
    target, pin = install(original, fetched, work)
    stock_clock(target, pin, kit, work)
    maze_clock(target, pin, kit, work, 200)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("original", "fetched", "kit", "work"):
        cli.add_argument(name,type=Path)
    args = cli.parse_args()
    run(*(p.resolve() for p in (args.original,args.fetched,args.kit,args.work)))
