"""Play a fresh original 2048 through the organizer and read its pictured outcome."""
import argparse
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
KEYS = BENCH/"worded-game-starts/direction-bindings"
sys.path.insert(0,str(KEYS))
from play import DATE, install, read
from score_game import measure


def play(root, role, seed, package, kit, assets, *, trial_study=HERE, seed_prefix="merge-faces-"):
    study = KEYS/"sentences" if role=="previous" else trial_study
    pin = read(study/"release.json")["notebook"]
    book = package/"sdcp-contest.ipynb"
    assert sha256(book.read_bytes()).hexdigest() == pin
    modules = package/"installed" if (package/"installed").exists() else package/"source"
    name = f"seed-{seed}-{role}"
    root.mkdir(parents=True,exist_ok=True)
    target = root/name
    target.mkdir()
    shutil.copytree(kit,target/"kit",ignore=shutil.ignore_patterns("assets","__pycache__",".git"))
    game = install(target/"kit","arrows",assets)
    camera = target/"game"
    with (target/"game.log").open("w") as log:
        subprocess.run([sys.executable, BENCH/"unfamiliar-paddle/play.py",modules,target/"kit",book,camera,game,
                        "--minutes",".5","--day",DATE,"--seed-salt",seed_prefix+seed],
                       stdout=log,stderr=subprocess.STDOUT,check=True)
    dest = root/"evidence"/name
    dest.mkdir(parents=True)
    with tarfile.open(dest/"game.tar.gz","w:gz",compresslevel=1) as bundle:
        for filename in ("turns.jsonl","pictures","pictures.json","camera-requests.jsonl","practice.json",
                         "submission.parquet","gga_run_details.json"):
            bundle.add(camera/filename, arcname=filename)
    measure(camera,dest,"arrows",pin,target/"kit","sentences")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("role",choices=("previous","trial"))
    parser.add_argument("seed",choices=("1","2"))
    parser.add_argument("package",type=Path)
    parser.add_argument("kit",type=Path)
    parser.add_argument("--assets",type=Path)
    a=parser.parse_args()
    play(a.root.resolve(),a.role,a.seed,a.package.resolve(),a.kit.resolve(),a.assets)
