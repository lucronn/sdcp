"""Adapt only the starting map and canvas dimensions to Boxoban test puzzle zero."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "card-pairs"))
from prepare import prepare

LEVELS_SHA256 = "272928a4e7c185fdf84daa523b298750b6ff08703cb0c20d3be7eff93acc5256"


def adapt_map(original, levels, workspace, index):
    fixture = json.loads((HERE / "fixture.json").read_bytes())
    pinned = fixture["games"]["original"]
    for name, digest in pinned["files"].items():
        assert sha256((original / name).read_bytes()).hexdigest() == digest
    raw = levels.read_bytes()
    assert sha256(raw).hexdigest() == LEVELS_SHA256
    first = raw.decode().split("\n\n")[index].splitlines()
    assert first[0].strip() == f"; {index}"
    rows = first[1:]
    assert len(rows) == 10 and all(len(line) == 10 for line in rows)
    tiles = {
        "#": "WALL",
        " ": "EMPTY",
        ".": "VOID",
        "$": "BLOCK",
        "@": "PLAYER",
        "*": "SUCCESS_BLOCK",
    }
    grid = ",\n".join("  [" + ", ".join(tiles[c] for c in row) + "]" for row in rows)
    game = workspace / "original"
    game.mkdir(parents=True)
    for name in pinned["files"]:
        shutil.copyfile(original / name, game / name)
    config = game / "constants.js"
    header, old = config.read_text().split("export const levelOneMap = ", 1)
    assert old.startswith("[") and old.rstrip().endswith("]")
    assert header.count("height: 675,") == header.count("width: 600,") == 1
    header = header.replace("height: 675,", "height: 750,").replace(
        "width: 600,", "width: 750,"
    )
    config.write_text(header + "export const levelOneMap = [\n" + grid + "\n]\n")
    pinned["files"]["constants.js"] = sha256(config.read_bytes()).hexdigest()
    fixture["viewport"] = [1050, 880]
    return fixture


def mount(organizer, original, levels, workspace, kit):
    fixture = adapt_map(original, levels, workspace, 0)
    config_path = workspace / "transfer-fixture.json"
    config_path.write_text(json.dumps(fixture, indent=2) + "\n")
    prepare(organizer, workspace, kit, config_path)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("organizer", "original", "levels", "workspace", "kit"):
        cli.add_argument(key, type=Path)
    mount(**vars(cli.parse_args()))
