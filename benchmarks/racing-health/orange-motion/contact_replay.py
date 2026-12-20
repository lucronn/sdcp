"""Replay archived organizer decisions, counting orange pixels the trial removed."""

import argparse
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import json
import sys
from types import SimpleNamespace

from PIL import ImageChops


def evaluate(root, runtime, sdk, *, witness=None, export=None):
    sys.path[:0] = [str(runtime), str(sdk)]
    import agent

    driver = agent.Agent()
    folder = root / "pictures" if (root / "pictures").is_dir() else root.parent / "pictures"

    @lru_cache(8)
    def picture(key):
        data = (folder / (key + ".jpg")).read_bytes()
        assert sha256(data).hexdigest() == key
        return data

    changes, altered = [], []
    prior = {}
    raw = None
    course = agent.track_course
    native = agent.footprint_route
    apply = getattr(agent.RaceScroll, "collision_obstacles", None)
    if apply is not None:

        def instrument(state, current, player, frame, cadence):
            nonlocal raw
            selected = apply(state, current, player, frame, cadence)
            raw = current if selected is not current else None
            removed = ImageChops.subtract(current, selected)
            box = removed.getbbox()
            if box:
                assert not ImageChops.subtract(selected, current).getbbox()
                area = (player[0] - 22, player[1] - 22, player[0] + 23, player[1] + 23)
                assert (
                    box[0] >= area[0]
                    and box[1] >= area[1]
                    and box[2] <= area[2]
                    and box[3] <= area[3]
                )
                prior[frame] = {
                    "frame": frame,
                    "pixels": removed.histogram()[255],
                    "box": list(box),
                    "player": list(player[:2]),
                    "speed": state.speed,
                }
                if frame == witness and export:
                    export.mkdir(parents=True, exist_ok=True)
                    current.save(export / "original-mask.png")
                    selected.save(export / "selected-mask.png")
                    (export / "frame.jpg").write_bytes(picture(packet["image"]))
            return selected

        def inspect_route(line, obstacles, pickups, player, obs, *args, **kwargs):
            if raw is None:
                return course(line, obstacles, pickups, player, obs, *args, **kwargs)
            result = prior[obs.frame]
            origin = min(
                247, max(8, player[0] + agent.pending_track_motion(obs, obs.info["grid_frames"]))
            )

            def count(blocked, healing, ys, shifts, columns, rows, x0, y0, ticks, **prices):
                xs = [origin + (i - x0) * agent.TRACK_SPEED for i in range(len(columns))]
                original = agent.contact_patterns(raw, xs, sorted(blocked), 8, 8)
                changed = first = reachable = 0
                for tick, offset in enumerate(shifts, 1):
                    for iy, y in enumerate(ys):
                        span = tick - abs(iy - y0)
                        if span < 0:
                            continue
                        low, high = max(0, x0 - span), min(len(xs), x0 + span + 1)
                        bits = ((1 << (high - low)) - 1) << low
                        assert not blocked[y - offset] & ~original[y - offset]
                        difference = (
                            (blocked[y - offset] ^ original[y - offset]) & bits
                        ).bit_count()
                        reachable += high - low
                        changed += difference
                        if tick <= ticks:
                            first += difference
                baseline = native(
                    original, healing, ys, shifts, columns, rows, x0, y0, ticks, **prices
                )
                tested = native(
                    blocked, healing, ys, shifts, columns, rows, x0, y0, ticks, **prices
                )
                result.update(
                    reachable=reachable,
                    contact_changes=changed,
                    first_grid_changes=first,
                    original_plan=baseline,
                    trial_plan=tested,
                )
                return tested

            agent.footprint_route = count
            try:
                return course(line, obstacles, pickups, player, obs, *args, **kwargs)
            finally:
                agent.footprint_route = native

        agent.track_course = inspect_route
        agent.RaceScroll.collision_obstacles = instrument
    matched = 0
    try:
        for raw, turn in zip(
            (root / "packets.jsonl").read_text().splitlines(),
            (root / "turns.jsonl").read_text().splitlines(),
            strict=True,
        ):
            packet, turn = json.loads(raw), json.loads(turn)
            if "info" in packet:
                info = packet["info"]
            obs = SimpleNamespace(
                **(
                    packet
                    | {
                        "info": info,
                        "image": picture(packet["image"]),
                        "frames": [(t, picture(h)) for t, h in packet["frames"]],
                    }
                )
            )
            action = driver.step(obs, [])
            expected = [turn["tool"], turn["params"]]
            actual = [action.tool, action.params]
            if actual == expected:
                matched += 1
            else:
                changes.append({"frame": obs.frame, "original": expected, "replayed": actual})
            if obs.frame in prior:
                altered.append(prior.pop(obs.frame))
    finally:
        agent.track_course, agent.footprint_route = course, native
        if apply is not None:
            agent.RaceScroll.collision_obstacles = apply
    return dict(matched=matched, changed=changes, altered=altered)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "runtime", "sdk"):
        parser.add_argument(name, type=lambda p: Path(p).resolve())
    parser.add_argument("--witness", type=int)
    parser.add_argument("--export", type=Path)
    args = parser.parse_args()
    print(json.dumps(evaluate(**vars(args)), indent=2))
