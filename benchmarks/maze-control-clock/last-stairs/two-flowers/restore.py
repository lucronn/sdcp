"""Recover the measured October pair from the original cameras without playing another game."""
from argparse import ArgumentParser
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from check import check, read
from run import HERE, prepare

BENCH = HERE.parents[2]
sys.path.insert(0,str(BENCH/"submission-output/public-roster/hosted-linux"))
from prepare import stage
sys.path.insert(0,str(BENCH/"flight-closing"))
from verify import fetch


def restore(root):
    root.mkdir(parents=True,exist_ok=True)
    record = read(HERE/"october.json")
    archive = record["downloads"]["october-cameras.tar.zst"]
    original = fetch(root,"maze-two-visible-flowers-trial","october-cameras.tar.zst",archive["sha256"])
    if original.stat().st_size != archive["bytes"]:
        raise ValueError("October camera size differs from registration")
    with TemporaryDirectory(dir=root) as temp:
        work = Path(temp)
        stage(work/"released",notebook_release=read(BENCH/"first-person-maze/opening-bounds/stock-clock/inputs.json"))
        prepare(work)
        subprocess.run(["tar","-xf",original,"-C",work],check=True)
        result = check(work)
        if result != record["comparison"]:
            raise ValueError("Independent October reconstruction differs from the original measurement")
        print("Reproduced both clocks, the opening evidence, independent score readings and all original controls.")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root",type=Path)
    restore(cli.parse_args().root.resolve())
