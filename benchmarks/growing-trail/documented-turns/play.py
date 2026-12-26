"""Play the public notebook through the organizer on a pinned Snake board with a documented layout."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
TRAIL = HERE.parent
BENCH = TRAIL.parent
PARENT = BENCH / "crate-pushing/walking-cost/alternate-pushes/startup"
HOST = BENCH / "submission-output/public-roster/hosted-linux"
FIELD = "field"
SEEDS = {"wide": ("2031-04-08", [800, 600]), "tall": ("2031-11-17", [640, 720])}
SEEDS["fresh-tall"] = SEEDS["tall"]
SALTS = {"wide":"worded-trail", "tall":"worded-trail", "fresh-tall":"worded-trail-2031-11-17"}
DIRECTIONS = ("right", "down", "left", "up")
ORIGINAL = ("ArrowRight", "ArrowDown", "ArrowLeft", "ArrowUp")
LAYOUTS = {
    "arrows": (ORIGINAL, "Use the arrow keys (up, down, left, right) to turn. You keep moving between turns."),
    "table": (tuple("fjku"), "Steer the moving chain using K (left), J (down), U (up), and F (right). You keep moving between turns."),
    "sentences": (tuple("ukfj"), "To turn the moving chain, tap the F key to go left, tap the J key to go up, tap the K key to go down and tap the U key to go right. You keep moving between turns."),
}

def read(path):
    return json.loads(path.read_bytes())

def save(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n")

def prepare(sdk, kit, seed, layout, asset=None):
    source = read(TRAIL / "protocol.json")
    run_path(str(TRAIL / "prepare.py"))["prepare"](sdk, kit, asset)
    game = kit / "assets/field.html"
    html = game.read_bytes()
    assert sha256(html).hexdigest() == source["asset_sha256"]
    keys, brief = LAYOUTS[layout]
    if keys != ORIGINAL:
        for old, letter in zip((39, 40, 37, 38), keys, strict=True):
            before = f"e.which === {old} &&".encode()
            assert html.count(before) == 1
            html = html.replace(before, f"e.which === {ord(letter.upper())} &&".encode())
        game.write_bytes(html)
    _, size = SEEDS[seed]
    entry = read(kit / "games.json")["games"]["field_a"]
    entry.update(controls=brief, viewport=size)
    save(kit/"games.json", dict(default_minutes=.5, default_viewport=size, games={FIELD:entry}))
    return dict(original=source["asset_sha256"], served=sha256(html).hexdigest(), keys=keys,
                layout=layout, controls=brief, size=size)

def play(root, sdk, package, role, seed, layout, asset, *, release=None, seconds=30, controls=None, seed_salt=None):
    pin = read(release or (PARENT if role == "selected" else HERE) / "release.json")
    book = package / "sdcp-contest.ipynb"
    modules = package / "installed"
    if not modules.is_dir():
        modules = package / "source"
    assert sha256(book.read_bytes()).hexdigest() == pin["notebook"]
    folder = root / f"{seed}-{layout}-{role}"
    folder.mkdir()
    kit = folder / "kit"
    fixture = prepare(sdk, kit, seed, layout, asset)
    if controls is not None:
        registry=read(kit/"games.json")
        registry["games"][FIELD]["controls"]=controls
        save(kit/"games.json",registry)
        fixture["controls"]=controls
    save(folder / "fixture.json", fixture)
    game = folder / "game"
    with (folder / "practice.log").open("x") as log:
        subprocess.run([sys.executable, BENCH/"unfamiliar-paddle/play.py", modules, kit, book, game, FIELD,
                        "--minutes", str(seconds/60), "--day", SEEDS[seed][0], "--seed-salt",
                        SALTS[seed] if seed_salt is None else seed_salt],
                       stdout=log,stderr=subprocess.STDOUT,check=True)
    listener = read(game/"notebook/listening.json")
    served = dict(notebook=listener["notebook_sha256"], agent=sha256((game/"notebook/agent.py").read_bytes()).hexdigest())
    assert served["notebook"] == pin["notebook"]
    save(game/"served.json", served)
    with tarfile.open(root/"evidence"/(folder.name+".tar.gz"), "w:gz", compresslevel=3) as tar:
        tar.add(folder/"fixture.json", arcname="fixture.json")
        tar.add(kit/"games.json",arcname="games.json")
        for name in ("served.json", "turns.jsonl", "pictures", "pictures.json", "camera-requests.jsonl",
                     "practice.json", "submission.parquet", "gga_run_details.json", "notebook/listening.json"):
            tar.add(game/name,arcname=name)
    print(folder.name, "completed",flush=True)

def run(root, seeds, layouts, local=None):
    root.mkdir(parents=True)
    (root/"evidence").mkdir()
    if local:
        sdk, selected, candidate, asset = local
        packages = dict(selected=selected,candidate=candidate)
    else:
        stage = run_path(str(HOST / "prepare.py"))["stage"]
        packages = {role:root/role for role in ("selected", "candidate")}
        for role, release in (("selected", PARENT), ("candidate", HERE)):
            stage(packages[role], notebook_release=read(release/"release.json"))
        sdk, asset = packages["selected"]/"kit", None
    for seed in seeds:
        for layout in layouts:
            idx = (0 if seed=="wide" else len(LAYOUTS)) + list(LAYOUTS).index(layout)
            roles = ("selected", "candidate") if idx%2==0 else ("candidate","selected")
            for role in roles:
                play(root,sdk,packages[role],role,seed,layout,asset)

if __name__ == "__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("output",type=Path)
    p.add_argument("--seeds",nargs="+",choices=SEEDS,default=list(SEEDS))
    p.add_argument("--layouts",nargs="+",choices=LAYOUTS,default=list(LAYOUTS))
    p.add_argument("--local",nargs=4,type=Path,metavar=("SDK","PREVIOUS","CANDIDATE","PINNED_HTML"))
    args=p.parse_args()
    run(args.output.resolve(),args.seeds,args.layouts,[p.resolve() for p in args.local] if args.local else None)
