"""Check two disputed walks and the actual turn-only controls in the first Ubuntu games."""

from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

from distant_step import journal
from survey_review import command, photo


# Hand-selected measurements from the two archived failure pictures, outside the player.
# Each pair of x coordinates lies inside the same painted face in the respective pictures.
WALKS = {
    "April": ("c", 15.4, 16.0, 7, 445, 425, .10271200161910536),
    "October": ("h", 113.0, 113.6, 4, 534, 538, .107083568044473),
}


def wall_height(game, digest, x):
    with photo(game, digest) as image:
        assert image.size == (1000, 760)
        patch = np.asarray(image.crop((x-2, 380, x+3, 680)), dtype=np.int16)
    floor = np.all(np.abs(patch[1:] - 220) <= 17, axis=2)
    assert floor.any(axis=0).all()
    heights = 1 + floor.argmax(axis=0)
    assert np.ptp(heights) <= 2
    return int(np.median(heights))


def check(source, notebook, cameras):
    pins = json.loads((Path(__file__).parent / "nearer-wall/builds.json").read_bytes())
    parent = json.loads((Path(__file__).parent / "result-screen/builds.json").read_bytes())["trial"]["notebook"]
    assert sha256(notebook.read_bytes()).hexdigest() == pins["trial"]["notebook"]
    cells = {c["id"]: "".join(c["source"]) for c in json.loads(notebook.read_bytes())["cells"]}
    for name in ("corridor", "agent"):
        assert cells[name] == f"%%writefile {name}.py\n" + (source / f"{name}.py").read_text()
    sys.path.insert(0, str(source.resolve()))
    from agent import game_thumbnail
    from corridor import (approaching_nearer_face, central_strip, floor_color,
                          scene_bounds, wall_profile)

    reports = {}
    for course, (case, start, stop, held_frames, x_before, x_after, speed) in WALKS.items():
        game = cameras / case
        packets, turns, _, frames = journal(game)
        assert json.loads((game / "practice.json").read_bytes())["notebook_sha256"] == parent
        assert len(packets) == len(turns)

        def jpeg(key):
            data = (game / "pictures" / f"{key}.jpg").read_bytes()
            assert sha256(data).hexdigest() == key
            return data

        im = game_thumbnail(jpeg(packets[0]["image"]), 480)
        box = scene_bounds(im)
        geometry = box, im.size, floor_color(im, box)

        @lru_cache(maxsize=64)
        def strip(key):
            return central_strip(jpeg(key), *geometry)

        @lru_cache(maxsize=16)
        def profile(key):
            return wall_profile(jpeg(key), *geometry)

        def confirms(old, new, expected):
            a, b = strip(old), strip(new)
            if a is None or b is None or a[0] != b[0]:
                return False
            if not np.all(b[1]-a[1] == 1) or np.max(np.abs(b[2]-a[2])) > 12:
                return False
            return approaching_nearer_face(profile(old), profile(new), expected)

        i = next(i for i, t in enumerate(turns) if t["seconds"] == start)
        end = next(j for j in range(i+1, len(turns)) if turns[j]["tool"] != "skip")
        assert turns[end]["seconds"] == stop and command(turns[i]) == ("w", held_frames)
        receipts = [r["previous"] for r in turns[i+1:end+1]]
        assert any(a.get("ok") and a.get("tool") == "sequence" and not a.get("replaced") for a in receipts)
        old, new = packets[i]["image"], packets[end]["image"]
        expected = held_frames*speed
        assert confirms(old, new, expected)
        walk = {
            "from_seconds": start, "to_seconds": stop, "held_frames": held_frames,
            "pictures": [old, new],
            "center_height_pixels": [wall_height(game, key, 500) for key in (old, new)],
            "near_height_pixels": [wall_height(game, old, x_before), wall_height(game, new, x_after)],
            "near_columns_x": [x_before, x_after], "expected_depth_change": expected,
        }

        moving = [j for j, t in enumerate(turns) if command(t) is not None]
        checked = static = 0
        false_positives = []
        for j, k in zip(moving, moving[1:]):
            key, _ = command(turns[j])
            if key not in ("ArrowLeft", "ArrowRight"):
                continue
            ack = [t["previous"] for t in turns[j+1:k+1]]
            if not any(a.get("ok") and a.get("tool") == "sequence" and not a.get("replaced") for a in ack):
                continue
            if any(set(p["held"]["keys"]) - {key} for p in packets[j:k+1]):
                continue
            before, after = packets[j]["image"], packets[k]["image"]
            checked += 1
            if confirms(before, after, expected):
                false_positives.append(turns[j]["seconds"])
            assert not confirms(before, before, expected)
            static += 1
        assert checked and not false_positives
        reports[course] = {
            "disputed_walk": walk, "corroborated": True, "yaw_intervals_checked": checked,
            "stationary_controls_checked": static, "false_confirmations": false_positives,
            "camera_frames": len(frames),
        }
        if course == "April":
            earlier = []
            for first, repeated in ((9.8, start), (10.4, stop)):
                fields = []
                for seconds in (first, repeated):
                    with photo(game, frames[round(seconds*20)]) as image:
                        fields.append(image.crop((200, 185, 800, 679)).tobytes())
                assert fields[0] == fields[1]
                earlier.append({"first_seconds": first, "repeated_seconds": repeated,
                                "playfield_rgb_sha256": sha256(fields[0]).hexdigest()})
            reports[course]["earlier_identical_playfield_pairs"] = earlier
    return reports


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source", "notebook", "cameras"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    print(json.dumps(check(args.source, args.notebook, args.cameras), indent=2))
