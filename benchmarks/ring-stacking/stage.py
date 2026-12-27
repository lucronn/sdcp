"""Stage a pinned upstream game in the organizer with its public identity withheld."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import tarfile
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
SOURCE = "492a3f0a43fa25b65c10bf42a3c24b926fd10c7a"
DIGEST = "06c879b8216f86038e8a330cf9e10ca7c6b904b339fa68f39dc665a447f5823a"
URL = f"https://codeload.github.com/Douile/tower-of-hanoi/tar.gz/{SOURCE}"
SDK = HERE.parent / "submission-output/public-roster/hosted-linux/inputs.json"
GOAL = ("Transfer the whole stack of rings to the rightmost peg. Move one ring at a time. "
        "Only lift the top ring. A larger ring may never rest on a smaller one.")
CONTROLS = ("Left and Right select a peg. Press Space to lift the top ring or to drop it on the selected peg.")
CASES = {"wide": (960, 720, 30), "narrow": (540, 820, 30), "four": (1050, 640, 60)}


def stage(sdk, archive, dest, case):
    if not archive.is_file():
        with urlopen(URL, timeout=40) as remote:
            data = remote.read()
        if sha256(data).hexdigest() != DIGEST:
            raise ValueError("Unexpected upstream game archive")
        archive.write_bytes(data)
    if sha256(archive.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Upstream game archive changed")
    dest.mkdir(parents=True, exist_ok=False)
    for name, expected in json.loads(SDK.read_bytes())["files"].items():
        if name.startswith(("gga/", "kaggle_evaluation/")):
            data = (sdk / name).read_bytes()
            if sha256(data).hexdigest() != expected:
                raise ValueError(f"Organizer file changed: {name}")
            path = dest / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
    game = dest / "assets" / "board"
    (game / "assets").mkdir(parents=True)
    with tarfile.open(archive) as bundle:
        for name in ("index.html", "tower_of_hanoi.min.js", "LICENSE",
                     *(f"assets/{icon}.svg" for icon in ("minus-square","pause","play","plus-square","restart","settings"))):
            (game / name).write_bytes(bundle.extractfile(f"tower-of-hanoi-{SOURCE}/{name}").read())
    width, height, seconds = CASES[case]
    task = GOAL if case != "four" else "Before moving any ring, use the plus button to start with four rings. " + GOAL
    manifest = {"default_minutes": seconds/60, "default_viewport": [width, height],
                "games": {"board": {"title": "Practice board", "genre": "Puzzle", "published": False,
                                    "entry": "board/index.html", "description": task, "controls": CONTROLS}}}
    (dest / "games.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for label in ("sdk", "archive", "dest"):
        parser.add_argument(label, type=Path)
    parser.add_argument("case", choices=CASES)
    a = parser.parse_args()
    stage(a.sdk, a.archive, a.dest, a.case)
