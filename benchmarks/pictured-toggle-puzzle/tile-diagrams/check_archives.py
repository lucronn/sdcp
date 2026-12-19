"""Read the printed effect before each archived physical click, then compare the actual board."""

import json
import sys
import tarfile
from hashlib import sha256
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image

import tile_toggle as player

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from verify import board_state


def records(folder):
    with tarfile.open(folder / "take1.tar.gz") as tape:
        def get(name):
            return tape.extractfile("take1/" + name).read()
        rows = [json.loads(line) for line in get("turns.jsonl").splitlines()]
        images = {}
        for key in dict.fromkeys(r["image"] for r in rows):
            jpeg = get("pictures/" + key + ".jpg")
            assert sha256(jpeg).hexdigest() == key
            images[key] = Image.open(BytesIO(jpeg)).convert("RGB")
        final = Image.open(BytesIO(get("board-after.png"))).convert("RGB")
    return rows, images, final


def archive(folder, side=5):
    rows, images, final = records(folder)
    layout = None
    previous = (None, {})
    seen, moves = set(), []
    for row in rows:
        image = images[row["image"]]
        gray = np.asarray(image.convert("L"), dtype=np.int16)
        layout = layout or player._read_layout(gray)
        state, icons = None, {}
        if layout and player._borders_present(gray, layout[0], layout[1]):
            state = player._states(player._samples(gray, *layout[:2]), *layout[2:])
            if state is not None:
                icons = player.pictured_effects(gray, layout, state)
        if "input" in row:
            assert row["tool"] == "click" and int(row["input"]["down"]["start_ns"]) > row["ns"]
            assert state == board_state(image, side)
            x, y = (row["params"][k] for k in ("x", "y"))
            origin = (248 - side*48)//2
            cell = (y-origin)//48 * side + (x-origin)//48
            predicted = icons.get(cell)
            if previous[0] != state or previous[1].get(cell) != predicted:
                predicted = None
            moves.append({"before": state, "cell": cell, "first": cell not in seen, "pictured": predicted})
            seen.add(cell)
        previous = state, icons
    end = board_state(final, side)
    first = [m for m in moves if m["first"]]
    for i, move in enumerate(moves):
        following = moves[i+1]["before"] if i+1 < len(moves) else end
        move["actual"] = move["before"] ^ following
    def counts(group):
        measured = [m for m in group if m["pictured"] is not None]
        return {"physical_clicks": len(group), "legible": len(measured),
                "exact": sum(m["pictured"] == m["actual"] for m in measured)}
    return {"all": counts(moves), "first_on_tile": counts(first)}


def check():
    root = HERE.parent / "split-grid-lines"
    return {name: archive(root / name) for name in ("repeat5", "fresh5fixed", "fresh5random")}


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
