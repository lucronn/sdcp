"""Run matched organizer games and retain the original photos, actions and timings."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
CRATES = HERE.parents[1]
BENCH = CRATES.parent
CASES = ("37", "58", "79", "100", "mirrored")
FILES = ("turns.jsonl", "pictures", "pictures.json", "camera-requests.jsonl", "practice.json",
         "submission.parquet", "gga_run_details.json")


def play(root, kit, previous, candidate, case):
    root.mkdir(exist_ok=True, parents=True)
    gamekit = root / ("kit-" + case)
    packages = {"previous":previous, "candidate":candidate}
    parent = json.loads((CRATES/"pictured-movement/release.json").read_bytes())
    trial = json.loads((HERE/"builds.json").read_bytes())
    if case == "mirrored":
        shutil.copytree(kit, gamekit, ignore=shutil.ignore_patterns("assets", ".git", "__pycache__"))
        run_path(str(CRATES/"pictured-movement/play.py"))["install"](gamekit, "both")
        game = "board-1"
    else:
        stage = run_path(str(CRATES/"wall-scanlines/games.py"))["stage"]
        stage(kit, gamekit, int(case), [1050,880])
        game = "warehouse"
    roles = list(packages)
    if CASES.index(case) % 2:
        roles.reverse()
    for role in roles:
        package = packages[role]
        book = package/"sdcp-contest.ipynb"
        assert sha256(book.read_bytes()).hexdigest() == (parent if role=="previous" else trial)["notebook"]
        source = package/"installed" if (package/"installed").is_dir() else package/"source"
        out = root/f"{case}-{role}"
        command = [sys.executable, BENCH/"unfamiliar-paddle/play.py", source, gamekit, book, out, game,
                   "--minutes", ".5", "--day", "2030-02-16", "--seed-salt", "footsteps-" + case, "--profile-decisions"]
        with (root/(out.name+".log")).open("x") as log:
            subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=True)
        print(case, role, flush=True)


def archive(root, output, cases):
    with tarfile.open(output, "w:gz", compresslevel=3) as tar:
        for case in cases:
            for role in ("previous","candidate"):
                folder = root/f"{case}-{role}"
                for name in FILES:
                    tar.add(folder/name,arcname=folder.name+"/"+name)


def hosted(root, case):
    prepare = run_path(str(BENCH/"submission-output/public-roster/hosted-linux/prepare.py"))["stage"]
    install = run_path(str(BENCH/"four-in-a-row/build.py"))["install_helpers"]
    parent = json.loads((CRATES/"pictured-movement/release.json").read_bytes())
    trial = json.loads((HERE/"builds.json").read_bytes())
    for role,pins in (("previous",parent), ("candidate",dict(trial,release="warehouse-footsteps"))):
        package = root/role
        prepare(package, notebook_release=pins)
        install(package)
    play(root,root/"previous/kit",root/"previous",root/"candidate",case)
    archive(root,root/(case+".tar.gz"),[case])


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    p.add_argument("case", choices=[*CASES,"all"])
    p.add_argument("--local",nargs=3,type=Path,metavar=("SDK","PREVIOUS","CANDIDATE"))
    args = p.parse_args()
    root = args.root.resolve()
    if args.local:
        cases = CASES if args.case == "all" else [args.case]
        for case in cases:
            play(root,*(v.resolve() for v in args.local),case)
        archive(root,root/"mac-cameras.tar.gz",cases)
    else:
        assert args.case in CASES
        hosted(root,args.case)
