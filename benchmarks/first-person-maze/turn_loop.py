"""Reproduce the final continuous turn from the frozen notebook and original camera."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys
from types import SimpleNamespace

PIN = "5c526f1fce732525056e0ee0d21a207cd255d47124b8e93e6b6a633d1ea1433c"


def measure(source, notebook, run):
    assert sha256(notebook.read_bytes()).hexdigest() == PIN
    cells = {c["id"]: "".join(c["source"]) for c in json.loads(notebook.read_bytes())["cells"]}
    for name in ("agent", "corridor"):
        assert cells[name] == f"%%writefile {name}.py\n" + (source / (name + ".py")).read_text()
    sys.path.insert(0, str(source))
    from corridor import CorridorPlayer, profile
    from agent import game_thumbnail

    practice = json.loads((run / "practice.json").read_bytes())
    assert practice["notebook_sha256"] == PIN
    photos = json.loads((run / "pictures.json").read_bytes())
    turns = [json.loads(line) for line in (run / "turns.jsonl").read_bytes().splitlines()]
    def keys(t):
        return [k for step in t["params"].get("steps", ()) for k in step["keys"]]
    last_walk = max(t["seconds"] for t in turns if "w" in keys(t))
    player = CorridorPlayer()
    counts, views, samples = Counter(), Counter(), []
    for photo, turn in zip(photos, turns, strict=True):
        jpg = (run / "pictures" / (photo["image"] + ".jpg")).read_bytes()
        assert sha256(jpg).hexdigest() == turn["image_sha256"] == photo["image"]
        obs = SimpleNamespace(image=jpg, elapsed_s=photo["seconds"])
        assert player.decide(obs, game_thumbnail) == (turn["tool"], turn["params"])
        if obs.elapsed_s <= last_walk:
            continue
        if turn["tool"] == "skip":
            counts["wait"] += 1
            continue
        assert keys(turn) == ["ArrowRight"] and player.turn == "ArrowRight" and player.branch_direction is None
        counts["right"] += 1
        im = game_thumbnail(jpg, 240)
        heights, _ = profile(im, player.box, player.floor)
        center = median(heights[17:24])
        samples.append((center, obs.elapsed_s, photo["image"]))
        left, top, right, bottom = player.box
        crop = im.crop((left, top + int(.2*(bottom-top)), right, bottom))
        views[sha256(crop.tobytes()).hexdigest()] += 1
    shallowest = min(samples)
    return {"notebook": PIN, "matching_decisions": len(photos), "last_forward_seconds": last_walk,
            "following": dict(counts), "distinct_turn_views_excluding_timer": len(views),
            "release_turn_threshold": .40, "readings_under_threshold": sum(h < .40 for h, _, _ in samples),
            "smallest_wall_fraction": shallowest[0], "smallest_seconds": shallowest[1],
            "smallest_picture": shallowest[2]}


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for field in ("source","notebook","run"):
        parser.add_argument(field, type=Path)
    args = parser.parse_args()
    print(json.dumps(measure(args.source.resolve(), args.notebook, args.run), indent=2))
