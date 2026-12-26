"""Play a frozen notebook through the unmodified organizer against upstream Fifteen."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
RECORDER = HERE.parents[1] / "unfamiliar-paddle/play.py"
ASSETS = {
    "html": "58e73c5386b4e874f095dfc46595d5a058e4b9187da27ef9e26ee30d4f6a98f7",
    "js": "57e67af10c346848502a3e276b6e5c8ad165f036e137446355e7121ccc4c5e60",
    "wasm": "2a21f7ee97a650206cad76169eb4c138f5e9998c65c05dc1479583f688ad2919",
}
SEEDS = {3:418937, 4:732851}
CONTROLS = "Use the arrow keys to slide the pieces."
CLICK = "Click on a tile to slide it towards the hole."
GOAL = "Slide the tiles into numerical order from the top left, with the hole in the bottom right corner."


def prepare(root, upstream, sdk, side, preference, reference=False, *, seed=None, height=None):
    height = side if height is None else height
    kit = root / "kit"
    assets = kit / "assets"
    assets.mkdir(parents=True)
    for module in ("gga", "kaggle_evaluation"):
        shutil.copytree(sdk / module, kit / module, ignore=shutil.ignore_patterns("__pycache__"))
    for suffix, expected in ASSETS.items():
        original = (upstream / ("fifteen." + suffix)).read_bytes()
        assert sha256(original).hexdigest() == expected
        if suffix == "html":
            start = (":" + ",".join(map(str, [*range(1, side * height), 0])) if reference
                     else "%23" + str(SEEDS[side] if seed is None else seed))
            settings = (f'<script>history.replaceState(null, "", "#{side}x{height}{start}");</script>\n'
                        + (f'<script type="text/plain" class="preferences">arrow-semantics={preference}\n</script>\n'
                           if preference != "click" else ""))
            assert original.count(b"<head>") == 1
            original = original.replace(b"<head>", b"<head>\n" + settings.encode())
        (assets / ("fifteen." + suffix)).write_bytes(original)
    game = dict(title="Board", genre="puzzle", entry="fifteen.html", published=False,
                description=GOAL, controls=CLICK if preference == "click" else CONTROLS)
    (kit / "games.json").write_text(json.dumps(dict(default_viewport=[840,700], default_minutes=.5,
                                                    games={"board":game})))
    return kit


def play(root, upstream, sdk, package, role, side, preference, reference=False):
    target = root / (f"reference-{side}" if reference else f"{side}-{preference}-{role}")
    target.mkdir(parents=True)
    kit = prepare(target, upstream, sdk, side, preference, reference)
    out = target / "game"
    book = package / "sdcp-contest.ipynb"
    cmd = [sys.executable, RECORDER, package / "installed", kit, book, out, "board", "--minutes",
           str((2 if reference else 30)/60), "--day", "2031-06-12", "--seed-salt", "sliding-board"]
    with (target / "practice.log").open("x") as log:
        subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, check=True)
    served = json.loads((out / "notebook/listening.json").read_bytes())["notebook_sha256"]
    assert served == sha256(book.read_bytes()).hexdigest()
    print(target.name, served[:12], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "upstream", "sdk", "package"):
        parser.add_argument(name, type=lambda s:Path(s).resolve())
    parser.add_argument("role", choices=("selected","trial","reference"))
    parser.add_argument("--side", type=int, choices=SEEDS)
    parser.add_argument("--preference", choices=("tile","gap","click"))
    args = parser.parse_args()
    for side in ([args.side] if args.side else SEEDS):
        prefs = ([args.preference] if args.preference else (["click"] if args.role=="reference"
                 else ["tile","gap"] + (["click"] if side==3 else [])))
        for pref in prefs:
            play(args.root, args.upstream, args.sdk, args.package, args.role, side, pref, args.role=="reference")
