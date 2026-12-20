"""Check collision filtering and enumerate reachable contacts directly from picture masks."""

from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from PIL import Image, ImageChops, ImageDraw

HERE = Path(__file__).resolve().parent


def mask_examples(agent):
    old = Image.new("L", (256, 256))

    def box(field, rectangle):
        ImageDraw.Draw(field).rectangle(rectangle, fill=255)

    for bounds in ((20, 20, 27, 29), (191, 38, 203, 48), (124, 133, 128, 136)):
        box(old, bounds)
    current = Image.new("L", old.size)
    current.paste(old, (0, 24))
    for bounds in ((134, 154, 137, 158), (128, 177, 129, 179), (200, 203, 203, 207)):
        box(current, bounds)
    player = (128, 160, 0.6)

    def attempt(next_frame=44, next_cadence=4, next_marks=None, speed=6):
        state = agent.RaceScroll()
        state.squares = agent.road_marks(old)
        assert state.collision_obstacles(old, player, 40, 4) is old
        state.squares = agent.road_marks(current) if next_marks is None else next_marks
        state.speed = speed
        return state.collision_obstacles(current, player, next_frame, next_cadence)

    filtered = attempt()
    assert filtered.getpixel((126, 159)) and not filtered.getpixel((135, 155))
    assert filtered.getpixel((129, 178)) and filtered.getpixel((202, 205))
    assert attempt(next_frame=48) is current and attempt(next_cadence=3) is current
    assert attempt(next_marks=[(20, 44, 28, 54)]) is current and attempt(speed=9) is current
    roll = agent.RaceScroll()
    roll.squares = agent.road_marks(old)
    roll.collision_obstacles(old, player, 40, 4)
    roll.reset()
    assert roll.collision_obstacles(current, player, 44, 4) is current


def contacts(mask, x, y):
    """Read all 17 by 17 car footprints at once, including those outside the image."""
    values = np.asarray(mask, dtype=np.int32) // 255
    sums = np.pad(values.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    width, height = mask.size
    l, r = np.clip(x - 8, 0, width), np.clip(x + 9, 0, width)
    t, b = np.clip(y - 8, 0, height), np.clip(y + 9, 0, height)
    return sums[b, r] - sums[t, r] - sums[b, l] + sums[t, l] > 0


def positions(agent, player, obs, speed):
    cadence = obs.info["grid_frames"]
    x = min(247, max(8, player[0] + agent.pending_track_motion(obs, cadence)))
    y = min(249, max(8, player[1] + 6 * agent.planned_axis_motion(obs, "ArrowUp", "ArrowDown")))
    # Start from the real queued keys. Each further tick allows one cardinal move or a wait.
    points = {(x, y)}
    samples = []
    for tick in range(1, 27):
        points = {
            (ax + dx, ay + dy)
            for ax, ay in points
            for dx, dy in ((0, 0), (6, 0), (-6, 0), (0, 6), (0, -6))
            if 8 <= ax + dx <= 248 and min(y, 140) <= ay + dy <= max(y, 242)
        }
        scroll = round((cadence + tick) * speed)
        samples.extend((ax, ay - scroll, tick) for ax, ay in sorted(points))
    return np.array(samples, dtype=np.int32).T


def archived(agent, root, *, witness=324, export=None):
    folder = root / "mac-installed"
    source = folder / "pictures" if (folder / "pictures").is_dir() else root / "pictures"

    @lru_cache(16)
    def jpeg(key):
        data = (source / (key + ".jpg")).read_bytes()
        assert sha256(data).hexdigest() == key
        return data

    state = agent.RaceScroll()
    wanted = json.loads((HERE / "archived-trial.json").read_bytes())
    expected = {r["frame"]: r for r in wanted["altered"]}
    results = []
    evidence = None
    for raw in (folder / "packets.jsonl").read_text().splitlines():
        packet = json.loads(raw)
        if "info" in packet:
            info = packet["info"]
        obs = SimpleNamespace(
            **(
                packet
                | {
                    "info": info,
                    "image": jpeg(packet["image"]),
                    "frames": [(t, jpeg(h)) for t, h in packet["frames"]],
                }
            )
        )
        image = agent.track_image(obs.image)
        if image is None:
            continue
        colors = agent.race_colors(image)
        if colors.menu_blue.crop((30, 8, 226, 50)).histogram()[255] > 500:
            state.reset()
            continue
        prior = state.next_car
        near = prior[1:] if prior and prior[0] == obs.frame else None
        car = agent.track_player(colors.car, colors.filled, near)
        state.next_car = None
        cadence = info["grid_frames"]
        if car and 1 <= cadence <= 8:
            cx = car[0] + agent.pending_track_motion(obs, cadence)
            cy = car[1] + 6 * agent.planned_axis_motion(obs, "ArrowUp", "ArrowDown")
            state.next_car = (obs.frame + cadence, min(247, max(8, cx)), min(249, max(8, cy)))
        speed = state.observe(colors.hazards, obs.frame, obs)
        if car is None:
            continue
        original = agent.confirmed_road_edges(colors.hazards, colors.mixed)
        trial = state.collision_obstacles(original, car, obs.frame, cadence)
        lost = ImageChops.subtract(original, trial)
        if lost.getbbox() is None:
            continue
        assert obs.frame in expected and not ImageChops.subtract(trial, original).getbbox()
        x, y, tick = positions(agent, car, obs, speed)
        occupancy = contacts(original, x, y)
        changed = occupancy != contacts(trial, x, y)
        r = {
            "frame": obs.frame,
            "pixels": lost.histogram()[255],
            "box": list(lost.getbbox()),
            "player": list(car[:2]),
            "speed": speed,
            "reachable": len(tick),
            "contact_changes": int(changed.sum()),
            "first_grid_changes": int(changed[tick <= cadence].sum()),
        }
        assert all(expected[obs.frame][k] == v for k, v in r.items()), r
        results.append(r)
        if obs.frame == witness:
            examples = json.loads((HERE / "upstream-control.json").read_bytes())
            control = next(
                r for r in examples["changed_on_contact_pictures"] if r["frame"] == obs.frame
            )
            area = tuple(control["picture_box"])
            assert area in agent.road_marks(original) and area[3] < car[1] - 24
            without = original.copy()
            without.paste(0, area)
            difference = occupancy != contacts(without, x, y)
            assert difference.any()
            evidence = dict(
                r,
                picture=packet["image"],
                positive_control_box=list(area),
                positive_control_contacts=int(difference.sum()),
                positive_first_grid=int(difference[tick <= cadence].sum()),
                original_steps=control["recorded_plan"],
                masked_steps=control["without_obstacle"],
            )
            if export:
                export.mkdir(parents=True, exist_ok=True)
                image.save(export / "board.png")
                original.save(export / "original-mask.png")
                trial.save(export / "selected-mask.png")
    assert set(expected) == {r["frame"] for r in results} and evidence
    return dict(
        turns=len((folder / "packets.jsonl").read_bytes().splitlines()),
        altered=len(results),
        removed_pixels=sum(r["pixels"] for r in results),
        reachable=sum(r["reachable"] for r in results),
        changed_contacts=sum(r["contact_changes"] for r in results),
        example=evidence,
    )
