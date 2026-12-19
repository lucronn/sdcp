"""Classify each pictured one-nutrient gain on a continuous floor in the two parent games."""

from hashlib import sha256
import gzip
import json
from pathlib import Path
from evaluate import ARROWS, accepted
from verify import read_picture

HERE = Path(__file__).resolve().parent


def classify(folder):
    with gzip.open(folder / "run.json.gz") as fp:
        rows = json.load(fp)["turns"]
    changes = []
    for i, (before, after) in enumerate(zip(rows, rows[1:]), 1):
        a, b = before.get("hud") or {}, after.get("hud") or {}
        if (
            not a
            or not b
            or a["floor"] != b["floor"]
            or b["nutrients"] != a["nutrients"] + 1
        ):
            continue
        assert i >= 2
        issued = rows[i - 2]
        assert issued["frame"] + 4 == before["frame"] == after["frame"] - 4
        assert accepted(before, issued) and accepted(after, before)
        assert (
            issued["tool"] == "press_key"
            and issued["params"]["key"] in ARROWS
            and before["tool"] == "skip"
        )
        actor = issued["maze_tiles"].index("@")
        tile = actor + ARROWS[issued["params"]["key"]]
        assert abs(actor % 30 - tile % 30) <= 1 and issued["maze_tiles"][tile] == "f"
        assert issued["hud"] == a and b["battery"] == min(49, a["battery"] + 10)
        assert (
            actor == before["maze_tiles"].index("@") == after["maze_tiles"].index("@")
        )
        changes.append((issued, before, after))
    first = changes[0]
    for row in first:
        digest = row["image_sha256"]
        path = HERE / "harvest-pictures" / (digest + ".jpg")
        assert sha256(path.read_bytes()).hexdigest() == digest
        assert read_picture(path) == (row["maze_tiles"], row["hud"])
    return dict(
        observed_nutrient_increases=len(changes),
        arrows_into_pictured_flowers=len(changes),
        collected_while_player_stayed=len(changes),
        example_frames=[r["frame"] for r in first],
        example_jpegs=[r["image_sha256"] for r in first],
    )


if __name__ == "__main__":
    prior = HERE.parent / "maze-charge-shortage"
    print(
        json.dumps({d: classify(prior / d) for d in ("april", "september")}, indent=2)
    )
