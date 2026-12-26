"""Play a fixed 30-second warehouse under the public organizer and keep its camera."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
# Directions are in logical order right, down, left, up. Values are physical keys.
CASES = {
    "ordinary": (0, ("Right", "Down", "Left", "Up")),
    "horizontal": (0, ("Left", "Down", "Right", "Up")),
    "both": (0, ("Left", "Up", "Right", "Down")),
    "transfer": (1, ("Left", "Up", "Right", "Down")),
}


def install(kit, case):
    index, keys = CASES[case]
    origin = HERE.parent / "goal-check"
    fixture = json.loads((origin / f"fixture-{index}.json").read_bytes())
    assets = kit / "assets/board-1"
    archive = origin / f"board-{index}-source.tar.gz"
    with tarfile.open(archive) as tree:
        tree.extractall(assets, filter="data")
    hashes = fixture["games"]["original"]["files"]
    assert sorted(p.name for p in assets.iterdir()) == sorted(hashes)
    for name, digest in hashes.items():
        assert sha256((assets / name).read_bytes()).hexdigest() == digest
    constants = assets / "constants.js"
    source = constants.read_text()
    for direction, physical in zip(CASES["ordinary"][1], keys, strict=True):
        prefix = f"  [directions.{direction.lower()}]: "
        old = prefix + f"'Arrow{direction}',"
        assert source.count(old) == 1
        source = source.replace(old, prefix + f"'Arrow{physical}',")
    constants.write_text(source)
    game = dict(entry="board-1/index.html", title="board-1", genre="puzzle", published=False,
                description=fixture["description"], controls=fixture["controls"])
    (kit / "games.json").write_text(json.dumps(dict(default_minutes=1, default_viewport=fixture["viewport"], games={"board-1":game})))


def play(study, kit, package, case, role):
    folder = study / f"{case}-{role}"
    folder.mkdir(parents=True)
    copied = folder / "kit"
    shutil.copytree(kit, copied, ignore=shutil.ignore_patterns(".git", "assets", "__pycache__"))
    install(copied, case)
    with (folder/"game.log").open("w") as log:
        subprocess.run([sys.executable, BENCH/"unfamiliar-paddle/play.py", package/"installed", copied,
                        package/"sdcp-contest.ipynb", folder/"game", "board-1", "--minutes", "0.5",
                        "--day", "2030-01-13", "--seed-salt", "pictured-warehouse"], stdout=log, stderr=subprocess.STDOUT, check=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("output", "kit", "package"):
        p.add_argument(name, type=Path)
    p.add_argument("role", choices=("selected","candidate"))
    p.add_argument("cases", nargs="+", choices=CASES)
    args = p.parse_args()
    for case in args.cases:
        play(args.output.resolve(), args.kit.resolve(), args.package.resolve(), case, args.role)
        print(case, args.role, flush=True)
