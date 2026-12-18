"""Recreate every first changed course action and test the effect of restoring one pictured pickup."""

import argparse
import copy
import gzip
import json
import sys
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from optics import BENCH, HERE, solid_pixels
from PIL import ImageChops

sys.path.insert(0, str(BENCH / "racing-health/courses"))
from fast_courses import FastCourse
from road_pixels import race_colors, track_image, track_player


def journals(index):
    return [
        json.loads(
            gzip.decompress(
                (HERE / "course-runs" / f"{index:02d}-{mode}.json.gz").read_bytes()
            )
        )
        for mode in ("base", "trial")
    ]


def action_fields(action):
    return [action.tool, action.params]


def replay(index, agent=None):
    base, trial = journals(index)
    first = next(
        (
            row[0]
            for row, other in zip(base["turns"], trial["turns"], strict=True)
            if row[2:4] != other[2:4]
        ),
        None,
    )
    if first is None:
        return None
    game = FastCourse(base["seed"], False)
    game.rates = base["rates"]
    driver = agent.Agent() if agent else None
    for left, right in zip(base["turns"], trial["turns"], strict=True):
        frame, digest, tool, params, _ = left
        obs = game.observation()
        assert (
            sha256(obs.image).hexdigest() == digest == right[1]
            and obs.frame == frame == right[0]
        )
        if frame == first:
            break
        assert left == right
        if driver:
            assert action_fields(driver.step(obs, [])) == left[2:4]
        game.advance(SimpleNamespace(tool=tool, params=params))
    colors = race_colors(track_image(obs.image))
    player = track_player(colors.car, colors.filled)
    x, y, _ = player
    raw = colors.pickups.copy()
    raw.paste(0, (x - 8, y - 8, x + 9, y + 9))
    filtered = solid_pixels(raw)
    boxes = []
    visible = list(game.visible())
    for index_in_draw_order, ((tx, _, w, h, is_pickup, _), cy) in enumerate(visible):
        if not is_pickup:
            continue
        # Allow the one-pixel perimeter affected by JPEG decoding and resampling.
        box = (
            max(0, tx - w // 2 - 1),
            max(0, cy - h // 2 - 1),
            min(256, tx + (w - 1) // 2 + 2),
            min(256, cy + (h - 1) // 2 + 2),
        )
        if box[0] >= box[2] or box[1] >= box[3]:
            continue
        removed = ImageChops.subtract(raw, filtered).crop(box)
        if removed.getbbox():
            original = (
                tx - w // 2,
                cy - h // 2,
                tx + (w - 1) // 2 + 1,
                cy + (h - 1) // 2 + 1,
            )
            covered = set()
            for (ox, _, ow, oh, potion, _), oy in visible[index_in_draw_order + 1 :]:
                if potion:
                    continue
                for xx in range(
                    max(0, original[0], ox - ow // 2),
                    min(256, original[2], ox + (ow - 1) // 2 + 1),
                ):
                    for yy in range(
                        max(0, original[1], oy - oh // 2),
                        min(256, original[3], oy + (oh - 1) // 2 + 1),
                    ):
                        covered.add((xx, yy))
            clipped = w * h - max(0, min(256, original[2]) - max(0, original[0])) * max(
                0, min(256, original[3]) - max(0, original[1])
            )
            boxes.append((box, removed.histogram()[255], len(covered), clipped))
    assert len(boxes) == 1
    box, pixels, covered, clipped = boxes[0]
    entry = dict(
        index=index,
        seed=game.seed,
        frame=frame,
        photo=digest,
        pickup_box=box,
        removed_blue=pixels,
        pickup_pixels_covered_by_later_obstacles=covered,
        pickup_pixels_outside_the_board=clipped,
        raw_blue=raw.crop(box).histogram()[255],
        supported_blue=filtered.crop(box).histogram()[255],
        parent=left[2:4],
        candidate=right[2:4],
        parent_points=base["turns"][-1][-1][1],
        candidate_points=trial["turns"][-1][-1][1],
    )
    if agent:
        assert (
            agent.racing_pickup_bodies(colors.pickups, player).tobytes()
            == filtered.tobytes()
        )
        scroll = copy.deepcopy(driver.race_scroll)
        assert action_fields(driver.step(obs, [])) == entry["candidate"]
        restored = filtered.copy()
        restored.paste(raw.crop(box), box)
        for mask, expected in ((filtered, "candidate"), (restored, "parent")):
            with patch.object(agent, "racing_pickup_bodies", return_value=mask):
                assert (
                    action_fields(agent.race_action(obs, copy.deepcopy(scroll)))
                    == entry[expected]
                )
    return entry, obs.image


def inspect(agent=None, write=False):
    found = []
    for index in range(12):
        case = replay(index, agent)
        if case is None:
            continue
        entry, photo = case
        out = HERE / "course-pictures" / f"{entry['seed']}-{entry['frame']}.jpg"
        if write:
            out.parent.mkdir(exist_ok=True)
            out.write_bytes(photo)
        assert out.read_bytes() == photo
        found.append(entry)
    return found


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", type=Path)
    parser.add_argument("--official", type=Path)
    parser.add_argument("--write", action="store_true")
    options = parser.parse_args()
    agent = None
    if options.runtime or options.official:
        assert options.runtime and options.official
        sys.path[:0] = list(
            map(str, (options.runtime.resolve(), options.official.resolve()))
        )
        import agent

        ids = json.loads((HERE / "identity.json").read_bytes())
        assert (
            sha256((options.runtime / "agent.py").read_bytes()).hexdigest()
            == ids["candidate_agent"]
        )
    print(json.dumps(inspect(agent, options.write), indent=2))
