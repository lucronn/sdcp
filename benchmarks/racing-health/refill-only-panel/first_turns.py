"""Trace the first steering difference to detached blue marks or edges touching retained blue pixels."""

from argparse import ArgumentParser
from collections import deque
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch

from PIL import Image, ImageChops

HERE = Path(__file__).resolve().parent
HEALTH = HERE.parent
DRIVER = HEALTH / "stable-racing-edges/refills"
sys.path.insert(0, str(DRIVER.parent))
from edge_probe import read

sys.path.insert(0, str(HEALTH / "refill-reach"))
from reach import CATALOG, load_packets


def separate(packed, kept, width, height):
    original = Image.frombytes("1", (width, height), packed)
    solid = Image.frombytes("1", (width, height), kept)
    loose = {
        i
        for i, b in enumerate(
            ImageChops.logical_xor(original, solid).convert("L").tobytes()
        )
        if b
    }
    around = solid.load()
    detached_removed, edges_trimmed = original.copy(), original.copy()
    parts = []
    while loose:
        start = min(loose)
        loose.remove(start)
        queue, points, attached = deque([start]), [], False
        while queue:
            i = queue.popleft()
            x, y = i % width, i // width
            points.append((x, y))
            for ny in range(max(0, y - 1), min(height, y + 2)):
                for nx in range(max(0, x - 1), min(width, x + 2)):
                    if around[nx, ny]:
                        attached = True
                    at = ny * width + nx
                    if at in loose:
                        loose.remove(at)
                        queue.append(at)
        kind = "attached" if attached else "detached"
        target = edges_trimmed if attached else detached_removed
        xs, ys = zip(*points, strict=True)
        for point in points:
            target.putpixel(point, 0)
        parts.append(
            {
                "kind": kind,
                "pixels": len(points),
                "points": points,
                "box": [min(xs), min(ys), max(xs) + 1, max(ys) + 1],
            }
        )
    assert ImageChops.logical_and(detached_removed, edges_trimmed).tobytes() == kept
    assert ImageChops.logical_or(detached_removed, edges_trimmed).tobytes() == packed
    return {
        "none": packed,
        "both": kept,
        "detached": detached_removed.tobytes(),
        "attached": edges_trimmed.tobytes(),
    }, parts


def explain(driver, obs, catalog, agent):
    native = agent.solid_contact_pixels
    variants, components = {}, {}

    def evaluate(mode, override=None):
        def intervene(packed, width, height):
            key = (width, height, sha256(packed).hexdigest())
            if key not in variants:
                variants[key], components[key] = separate(
                    packed, native(packed, width, height), width, height
                )
            if override and override[0] == key:
                return override[1]
            return variants[key][mode]

        with patch.object(agent, "solid_contact_pixels", intervene):
            action = deepcopy(driver).step(obs, catalog)
        return [action.tool, action.params]

    actions = {
        mode: evaluate(mode) for mode in ("none", "both", "detached", "attached")
    }
    maps = []
    for (w, h, digest_value), parts in list(components.items()):
        key = (w, h, digest_value)
        for part in parts:
            points = part.pop("points")
            if actions["none"] == actions["both"]:
                continue
            for mode, result_key, value in (
                ("none", "remove_alone", 0),
                ("both", "restore_alone", 255),
            ):
                single = Image.frombytes("1", (w, h), variants[key][mode])
                for point in points:
                    single.putpixel(point, value)
                result = evaluate(mode, (key, single.tobytes()))
                part[result_key] = next(
                    (k for k in ("none", "both") if result == actions[k]), result
                )
            if part["remove_alone"] == "both" or part["restore_alone"] == "none":
                part["tested_pixels"] = [list(point) for point in sorted(points)]
        maps.append(
            {"size": [w, h], "sha256": digest_value, "removed_components": parts}
        )
    return actions, maps


def trace(race, frame, player, kit, role):
    sys.path[:0] = [str(player), str(kit)]
    import agent

    assert (
        sha256(Path(agent.__file__).read_bytes()).hexdigest()
        == read(DRIVER / "builds.json")["trial"]["agent"]
    )
    program = {
        r["frame"]: [r["tool"], r["params"]]
        for line in (race / "turns.jsonl").read_bytes().splitlines()
        for r in [json.loads(line)]
    }
    recorded_mode = "none" if role == "release" else "both"
    native = agent.solid_contact_pixels
    prefix_filter = (
        (lambda packed, width, height: packed) if role == "release" else native
    )
    driver, catalog, matched = agent.Agent(), None, 0
    for row, restore in load_packets(race):
        obs = restore()
        catalog = row.get(CATALOG, catalog)
        if obs.frame < frame:
            with patch.object(agent, "solid_contact_pixels", prefix_filter):
                act = driver.step(obs, catalog)
            assert [act.tool, act.params] == program[obs.frame]
            matched += 1
            continue
        assert obs.frame == frame
        actions, maps = explain(driver, obs, catalog, agent)
        assert actions[recorded_mode] == program[frame]
        return {
            "picture": sha256(obs.image).hexdigest(),
            "matched_prior": matched,
            "recorded_mode": recorded_mode,
            "actions": actions,
            "maps": maps,
        }
    raise ValueError("Missing steering decision")


def probe_road(root, road, row, player, kit):
    if not row["complete"]:
        return {"reason": "incomplete clock"}
    frame = row["between_drivers"]["first_different_request"]
    if frame is None:
        return {"reason": "identical steering"}
    folder = root / row["selected"] / road
    cams = {
        role: trace(folder / (road + "-" + role), frame, player, kit, role)
        for role in ("release", "trial")
    }
    assert [v["picture"] for v in cams.values()] == row["between_drivers"][
        "picture_at_request"
    ]
    return {"frame": frame, "cameras": cams}


def inspect(root, player, kit, results):
    return {
        road: probe_road(root, road, row, player, kit)
        for road, row in results["roads"].items()
    }


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for n in ("recordings", "refill_player", "kit"):
        p.add_argument(n, type=Path)
    p.add_argument("--write", action="store_true")
    a = p.parse_args()
    data = inspect(
        a.recordings.resolve(),
        a.refill_player.resolve(),
        a.kit.resolve(),
        read(HERE / "results.json"),
    )
    dest = HERE / "first-turns.json"
    if a.write:
        dest.write_text(json.dumps(data, indent=2) + "\n")
    else:
        assert data == read(dest)
    print("Checked first turns on", len(data), "roads.")
