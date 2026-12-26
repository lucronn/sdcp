"""Rebuild both players from the released source and run the registered CPU comparison."""
import argparse
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys
import tarfile

from benchmark import HERE, compare, digest, read

BENCH = HERE.parent.parent


def native_modules(package):
    notebook = read(package / "sdcp-contest.ipynb")
    helpers, = [cell for cell in notebook["cells"] if cell.get("id") == "native-helpers"]
    source = "".join(helpers["source"])
    subprocess.run([sys.executable, "-c", source + "\nassert len(results) == 6 and all(results.values())"],
                   cwd=package/"source", check=True)


def stage(out):
    previous, candidate = out / "previous", out / "candidate"
    stage_release = run_path(str(BENCH/"submission-output/public-roster/hosted-linux/prepare.py"))["stage"]
    stage_release(previous, notebook_release=read(HERE/"release.json"), keep_source_archive=True)
    src = candidate / "source"
    src.mkdir(parents=True)
    with tarfile.open(previous/"practice-source.tar.gz") as archive:
        archive.extractall(src, filter="data")
    subprocess.run(["patch", "-p1", "-i", HERE/"planner.patch"], cwd=src, check=True)
    shutil.copyfile(HERE/"test_trail_routes.py", src/"tests/test_trail_routes.py")
    book = candidate/"sdcp-contest.ipynb"
    subprocess.run([sys.executable, "build_submission.py", book], cwd=src, check=True)
    assert digest(book) == read(HERE/"builds.json")["trial"]["notebook"]
    for package in (previous, candidate):
        native_modules(package)
    return previous, candidate, previous/"kit"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=lambda s: Path(s).resolve())
    args = parser.parse_args()
    previous, candidate, kit = stage(args.out)
    compare(previous, candidate, kit, args.out / "evidence")
