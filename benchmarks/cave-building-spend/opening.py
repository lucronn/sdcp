"""Compare the pictured opening tiles on the two Mac practice dates using the frozen contestant."""

import json
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path

from verify import GAMES, HERE, read


def opening(runtime, assets):
    sys.path.insert(0, str(runtime.resolve()))
    import agent

    assert (
        sha256(Path(agent.__file__).read_bytes()).hexdigest()
        == read(HERE / "identity.json")["parent_agent"]
    )
    samples = {}
    for role in ("mac-parent", "mac-september-parent"):
        game = read(GAMES / (role + ".json.gz"))
        scene = game["practice"]["cave_survival"]["best_battle_hud_interval"]
        photo = scene["images"]["start"]
        key = game["images"][photo["image"]]
        raw = (assets / key).read_bytes()
        turn = next(r for r in game["turns"] if r["frame"] == scene["start_frame"])
        assert sha256(raw).hexdigest() == photo["sha256"] == turn["image_sha256"]
        tiles = agent.cave_tiles(agent.cave_image(raw, bands=True))
        samples[role] = {
            "frame": turn["frame"],
            "picture": key,
            "tiles": [[x, y, k] for (x, y), k in sorted(tiles.items())],
            "counts": dict(sorted(Counter(tiles.values()).items())),
        }

    def cells(sample):
        return {(x, y): k for x, y, k in sample["tiles"]}

    a, b = map(cells, samples.values())
    return {
        "samples": samples,
        "distinct_tile_readings": sum(
            a.get(p) != b.get(p) for p in a.keys() | b.keys()
        ),
    }


if __name__ == "__main__":
    print(json.dumps(opening(*map(Path, sys.argv[1:])), indent=2))
