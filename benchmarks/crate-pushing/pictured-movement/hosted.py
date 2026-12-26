"""Build one frozen notebook and start a fresh headless practice game on Ubuntu."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
import tarfile

from play import BENCH, CASES, HERE, play


def run(root, case, role):
    parent = json.loads((BENCH/"worded-game-starts/direction-bindings/sentences/release.json").read_bytes())
    trial = json.loads((HERE/"candidate.json").read_bytes())
    package = root/"package"
    run_path(str(BENCH/"submission-output/public-roster/hosted-linux/prepare.py"))["stage"](package,notebook_release=parent)
    if role == "candidate":
        source = package/"source"
        subprocess.run(["patch","-p1","-i",HERE/"movement.patch"],cwd=source,check=True)
        assert sha256((source/"crate_puzzle.py").read_bytes()).hexdigest() == trial["crate_module"]
        subprocess.run([sys.executable,"build_submission.py",package/"sdcp-contest.ipynb"],cwd=source,check=True)
    assert sha256((package/"sdcp-contest.ipynb").read_bytes()).hexdigest() == (trial if role=="candidate" else parent)["notebook"]
    run_path(str(BENCH/"four-in-a-row/build.py"))["install_helpers"](package)
    (package/"installed").symlink_to(package/"source",target_is_directory=True)
    play(root,package/"kit",package,case,role)
    camera = root/f"{case}-{role}"/"game"
    output = root/"evidence"
    output.mkdir()
    with tarfile.open(output / f"{case}-{role}.tar.gz","w:gz",compresslevel=1) as archive:
        for name in ("turns.jsonl","pictures","pictures.json","camera-requests.jsonl","practice.json","submission.parquet","gga_run_details.json"):
            archive.add(camera/name,arcname=name)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root",type=Path)
    cli.add_argument("case",choices=CASES)
    cli.add_argument("role",choices=("selected","candidate"))
    args = cli.parse_args()
    run(args.root.resolve(),args.case,args.role)
