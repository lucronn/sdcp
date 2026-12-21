"""Build two pinned Boxoban fixtures with a board-independent goal check."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from prepare_transfer import adapt_map, prepare


def mount(organizer, original, levels, workspace, kit, index):
    fixture = adapt_map(original, levels, workspace, index)
    script = workspace / "original" / "Sokoban.js"
    lines = script.read_text()
    start = lines.index("    const rowsWithVoid =")
    end = lines.index("    if (isWin) {", start)
    replacement = (
        "    const isWin = levelOneMap.some(row => row.some(isVoid)) &&\n"
        "      levelOneMap.every((row, y) => row.every((cell, x) =>\n"
        "        !isVoid(cell) || this.board[y][x] === SUCCESS_BLOCK))\n\n"
    )
    script.write_text(lines[:start] + replacement + lines[end:])
    fixture["games"]["original"]["files"]["Sokoban.js"] = sha256(
        script.read_bytes()
    ).hexdigest()
    manifest = workspace / "fixture.json"
    manifest.write_text(json.dumps(fixture, indent=2) + "\n")
    prepare(organizer, workspace, kit, manifest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("organizer", "original", "levels", "workspace", "kit"):
        parser.add_argument(name, type=Path)
    parser.add_argument("index", type=int, choices=(0, 1))
    mount(**vars(parser.parse_args()))
