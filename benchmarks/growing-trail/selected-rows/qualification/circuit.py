"""Play three consecutive anonymous Snake games through each frozen notebook."""
import argparse
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
TRAIL = HERE.parents[1]
BENCH = TRAIL.parent
MIXED = BENCH / "mixed-practice-roster"
SELECTED = BENCH / "crate-pushing/walking-cost/alternate-pushes/startup"
PINS = {"selected": SELECTED / "release.json", "candidate": HERE.parent / "candidate.json"}
ARROWS = ("ArrowRight", "ArrowDown", "ArrowLeft", "ArrowUp")
ROOMS = {
    "field-a": (ARROWS, "Use the arrow keys (up, down, left, right) to turn. You keep moving between turns."),
    "field-b": (tuple("bnmv"), "Steer the moving chain using M (left), N (down), V (up), and B (right). You keep moving between turns."),
    "field-c": (tuple("mvbn"), "To turn the moving chain, tap the B key to go left, tap the N key to go up, tap the V key to go down and tap the M key to go right. You keep moving between turns."),
}
DATE = date(2032, 6, 14)
SALT = "snake-episode-keys-20261226"
SIZE = [800, 600]

def read(path):
    return json.loads(path.read_bytes())

def write(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")

def layout_html(original, keys):
    if keys == ARROWS:
        return original
    data = original
    for code, key in zip((39, 40, 37, 38), keys, strict=True):
        before = f"e.which === {code} &&".encode()
        assert data.count(before) == 1
        data = data.replace(before, f"e.which === {ord(key.upper())} &&".encode())
    return data

def stage(kit, target, asset):
    run_path(str(TRAIL / "prepare.py"))["prepare"](kit, target, asset)
    core = read(target / "games.json")["games"]["field_a"]
    original = (target / "assets/field.html").read_bytes()
    registry = {}
    for name, (keys, controls) in ROOMS.items():
        entry = name + ".html"
        (target / "assets" / entry).write_bytes(layout_html(original, keys))
        registry[name] = dict(core, entry=entry, controls=controls, viewport=SIZE)
    write(target / "games.json", dict(default_minutes=.5, default_viewport=SIZE, games=registry))

def play(package, kit, target):
    sys.path.insert(0, str(MIXED))
    run_path(str(MIXED / "play.py"))["play"](
        package / "installed", kit, package / "sdcp-contest.ipynb", target,
        games=",".join(ROOMS), anonymous=set(ROOMS), minutes=.5, day=DATE,
        seed_salt=SALT, record_listener=True,
    )

def retain(root):
    kit = root / "kit"
    hashes = {p.name:sha256(p.read_bytes()).hexdigest() for p in sorted((kit / "assets").glob("*.html"))}
    write(kit / "fixture-hashes.json", hashes)
    with tarfile.open(root / "snake-control-circuit.tar.gz", "w:gz", compresslevel=4) as tar:
        for rel in ("kit/games.json", "kit/fixture-hashes.json"):
            tar.add(root / rel, arcname=rel)
        for role in PINS:
            base = root / role
            top = ["episode-camera.json", "notebook/listening.json", "practice.json", "gga_run_details.json", "submission.parquet"]
            for room in ROOMS:
                top.extend(f"games/{room}/{name}" for name in ("practice.json", "turns.jsonl", "pictures", "pictures.json", "camera-requests.jsonl"))
            for rel in top:
                if (base / rel).exists():
                    tar.add(base / rel, arcname=f"{role}/{rel}")

def compare(args):
    args.root.mkdir(parents=True)
    dest = args.root / "kit"
    stage(args.kit, dest, args.asset)
    try:
        for role, pin in PINS.items():
            package = getattr(args, role)
            assert sha256((package / "sdcp-contest.ipynb").read_bytes()).hexdigest() == read(pin)["notebook"]
            with (args.root / (role + ".log")).open("x") as log:
                subprocess.run([sys.executable, __file__, "play", package, dest, args.root / role], stdout=log, stderr=subprocess.STDOUT, check=True)
            print(role, "completed", flush=True)
    finally:
        retain(args.root)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    for mode, paths in (("play", ("package","kit","root")), ("compare", ("kit","selected","candidate","root","asset"))):
        cmd = sub.add_parser(mode)
        for path in paths:
            cmd.add_argument(path, type=lambda s: Path(s).resolve())
    args = parser.parse_args()
    if args.mode == "compare":
        compare(args)
    else:
        play(args.package, args.kit, args.root)
