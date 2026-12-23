"""Stage the original first-person maze beside the pinned offline organizer."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import runpy
import tarfile
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
REV = "728d1e130384368e918598f12696fcb4776f16de"
GAME = ("https://codeload.github.com/h-webster/3dmaze/tar.gz/" + REV,
        "e476235d84af71e3a1ea75aea11a52df0e62307dae15edf351e54a2f1759c719")
P5 = ("https://registry.npmjs.org/p5/-/p5-1.11.11.tgz",
      "a79befb5295de4db3e216a7f56341fc95f4d5ab02f1556d7697858da0f5ddf92")
LIBS = ("lib/p5.js", "lib/addons/p5.sound.min.js")
FILES = ("LICENSE", "README.md", "index.html", "custom.html", "randomMaze.js", "sketch.js", "style.css")
CASES = {
    "a": ("2026-12-23", "corridor-first-dec23", "Find the green exit in the first-person maze.",
          "Move with WASD. Look around with the left and right arrow keys."),
    "b": ("2027-02-07", "corridor-first-feb07", "Reach the green finish in this first-person maze.",
          "Use WASD to move. Use the left and right arrows to turn."),
    "c": ("2027-04-19", "corridor-first-apr19", "Find the green exit in this first-person maze.",
          "Move with WASD. Look around using the left and right arrows."),
    "d": ("2027-06-08", "corridor-turn-jun08", "Reach the green exit in the first-person maze.",
          "WASD moves. Turn using the left and right arrow keys."),
    "e": ("2027-07-02", "corridor-survey-jul02", "Reach the green exit in this first-person maze.",
          "Move with WASD and turn with the left and right arrow keys."),
    "f": ("2027-08-18", "corridor-optics-aug18", "Find the green exit in this first-person maze.",
          "Use WASD to walk and use the left and right arrows to look around."),
    "g": ("2027-09-10", "corridor-get-bearing-sep10", "Reach the green exit in a first-person maze.",
          "Use WASD to move. Turn using the left and right arrow keys."),
    "h": ("2027-10-02", "corridor-side-oct02", "Find the green exit in a first-person maze.",
          "Walk with WASD and look around with the left and right arrow keys."),
    "i": ("2027-11-14", "corridor-transfer-nov14", "Reach the green exit in this first-person maze.",
          "Move with WASD and turn with the left and right arrow keys."),
    "j": ("2028-03-21", "corridor-doorway-mar21", "Find the green exit in a first-person maze.",
          "Move with WASD. Look around using the left and right arrows."),
    "k": ("2028-05-04", "corridor-transfer-may04", "Reach the green exit in this first-person maze.",
          "Use WASD to move. Turn with the left and right arrow keys."),
    "l": ("2028-06-16", "corridor-transfer-jun16", "Find the green exit in this first-person maze.",
          "Move using WASD. Use the left and right arrows to turn."),
    "m": ("2028-07-22", "corridor-transfer-jul22", "Reach the green exit in this first-person maze.",
          "Use WASD to move. Use the left and right arrow keys to look around."),
    "n": ("2028-09-06", "corridor-side-floor-sep06", "Reach the green exit in a first-person maze.",
          "Move with WASD. Look around with the left and right arrow keys."),
    "o": ("2029-01-11", "corridor-junction-jan11", "Reach the green exit in a first-person maze.",
          "Move with WASD. Look around with the left and right arrow keys."),
}


def pinned(path, source):
    url, expected = source
    if not path.exists():
        with urlopen(url, timeout=45) as response:
            data = response.read()
        if sha256(data).hexdigest() != expected:
            raise ValueError(f"Download differs from pin: {url}")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    if sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError(f"Archive differs from pin: {path}")
    return tarfile.open(path)


def stage(sdk, cache, output, case):
    copy = runpy.run_path(str(HERE.parent / "moving-lanes/stage.py"))["copy_organizer"]
    with pinned(cache / "maze.tar.gz", GAME) as game, pinned(cache / "vendor/p5.tgz", P5) as libs:
        copy(sdk, output)
        assets = output / "assets/corridor"
        assets.mkdir(parents=True)
        for name in FILES:
            data = game.extractfile(f"3dmaze-{REV}/{name}").read()
            if name.endswith(".html"):
                for lib in LIBS:
                    remote = ("https://cdn.jsdelivr.net/npm/p5@1.11.11/" + lib).encode()
                    if name == "index.html" and data.count(remote) != 1:
                        raise ValueError(f"Unexpected library link: {lib}")
                    data = data.replace(remote, lib.encode())
            (assets / name).write_bytes(data)
        for name in (*LIBS, "license.txt"):
            target = assets / (name if name in LIBS else "p5-license.txt")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(libs.extractfile("package/" + name).read())
    _, _, goal, controls = CASES[case]
    entry = dict(entry="corridor/index.html", title="Unfamiliar game", genre="puzzle",
                 published=False, description=goal, controls=controls)
    (output / "games.json").write_text(json.dumps(dict(default_minutes=1, default_viewport=[1000, 760],
                                                       games={"corridor": entry}), indent=2) + "\n")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("sdk", "cache", "output"):
        cli.add_argument(arg, type=Path)
    cli.add_argument("case", choices=CASES)
    stage(**vars(cli.parse_args()))
