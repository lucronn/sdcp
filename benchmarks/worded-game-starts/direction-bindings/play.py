"""Run one public notebook under the organizer with a pinned game and key legend."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
import tarfile
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
PARENT = BENCH / "four-color-memory/four-sampled-colors/recurring-readings"
HOST = BENCH / "submission-output/public-roster/hosted-linux"
DATE = "2030-01-13"
NUMBER_CASES = ("numbers", "arrows")
CASES = {
    "arrows": "Use your arrow keys to move the tiles.",
    "numbers": "Slide the tiles using H (left), J (down), K (up), and L (right).",
    "walk": "Walk one square per press: left=A, up=W, down=S, right=D.",
    "reverse": "Walk one square per press: left=D, up=S, down=W, right=A.",
}


SENTENCES = {
    "arrows": CASES["arrows"],
    "numbers": "To slide the tiles, press H to go left, press L to go right, press K to go up and press J to go down.",
    "walk": "To walk one square, tap the W key to step up, tap the D key to step right, tap the A key to step left and tap the S key to step down.",
    "reverse": "To walk one square, A takes you right, W takes you down, S takes you up and D takes you left.",
}


def read(path):
    return json.loads(path.read_bytes())


def put(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")


def install(kit, case, assets=None, *, sentences=False):
    numbers = case in NUMBER_CASES
    if numbers:
        fixture = read(BENCH / "animated-number-merge/fixture.json")
        pins = fixture["game_files"]
        repository, revision = "gabrielecirulli/2048", fixture["revision"]
        folder, registry = "field", fixture["registry"]
    else:
        fixture = read(BENCH / "crate-pushing/fixture.json")
        original = fixture["games"]["original"]
        pins = original["files"]
        repository, revision = original["repo"], original["revision"]
        folder = "board-1"
        registry = dict(default_minutes=1, default_viewport=fixture["viewport"], games={
            folder:dict(entry=folder + "/index.html", title=folder, genre="puzzle", published=False,
                        description=fixture["description"], controls=fixture["controls"])})
    if assets:
        raw = {name:(assets/name).read_bytes() for name in pins}
    else:
        url = "https://codeload.github.com/" + repository + "/legacy.tar.gz/" + revision
        with urlopen(url, timeout=60) as response:
            archive = response.read()
        if numbers:
            assert sha256(archive).hexdigest() == read(BENCH / "animated-number-merge/linux-release/sources.json")["game_archive"]
        with tarfile.open(fileobj=BytesIO(archive)) as tree:
            files = {m.name.partition("/")[2]:m for m in tree if m.isfile()}
            raw = {name:tree.extractfile(files[name]).read() for name in pins}
    for name, contents in raw.items():
        assert sha256(contents).hexdigest() == pins[name], name
        if case == "reverse" and name == "constants.js":
            for original, new in zip("aswd", "dwsa", strict=True):
                old = f"  {original}: '{original}',".encode()
                assert contents.count(old) == 1
                contents = contents.replace(old, f"  {original}: '{new}',".encode())
        path = kit / "assets" / folder / name
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_bytes(contents)
    game, = registry["games"]
    registry["games"][game]["controls"] = (SENTENCES if sentences else CASES)[case]
    put(kit / "games.json", registry)
    return game


def run(root, case, role, local=None, *, sentences=False):
    folder = root / (case + "-" + role)
    folder.mkdir(parents=True)
    package = folder / "package"
    trial = HERE / "sentences" if sentences else HERE
    pin = read((PARENT if role == "previous" else trial) / "release.json")
    if local:
        source, kit, assets = local
        from shutil import copytree
        package.mkdir()
        copytree(kit, package / "kit", ignore=lambda path, names: {"assets", "__pycache__", ".git"})
        book = source / "sdcp-contest.ipynb"
        modules = source / "installed"
    else:
        run_path(str(HOST / "prepare.py"))["stage"](package, notebook_release=pin)
        book, modules, assets = package / "sdcp-contest.ipynb", package / "source", None
    kit = package / "kit"
    assert sha256(book.read_bytes()).hexdigest() == pin["notebook"]
    game = install(kit, case, assets, sentences=sentences)
    seconds = 30 if case in NUMBER_CASES else 45
    with (folder / "game.log").open("w") as log:
        subprocess.run([sys.executable, BENCH / "unfamiliar-paddle/play.py", modules, kit, book,
                        folder / "game", game, "--minutes", str(seconds/60), "--day", DATE,
                        "--seed-salt", "bound-" + game], stdout=log, stderr=subprocess.STDOUT, check=True)
    camera = folder / "game"
    out = root / "evidence" / folder.name
    out.mkdir(parents=True)
    with tarfile.open(out / "game.tar.gz", "w:gz", compresslevel=1) as bundle:
        for name in ("turns.jsonl","pictures","pictures.json","camera-requests.jsonl","practice.json",
                     "submission.parquet","gga_run_details.json"):
            bundle.add(camera/name, arcname=name)
    subprocess.run([sys.executable, HERE / "score_game.py", camera, out, case, pin["notebook"], kit,
                    "sentences" if sentences else "legends"], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("case", choices=CASES)
    parser.add_argument("role", choices=("previous", "trial"))
    parser.add_argument("--local", type=Path, nargs=3, metavar=("PACKAGE", "PUBLIC_KIT", "GAME_ASSETS"))
    parser.add_argument("--sentences", action="store_true")
    args = parser.parse_args()
    run(args.root.resolve(), args.case, args.role, [p.resolve() for p in args.local] if args.local else None,
        sentences=args.sentences)
