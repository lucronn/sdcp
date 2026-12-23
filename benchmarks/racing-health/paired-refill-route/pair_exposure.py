"""Measure where two solid, moving refill pictures could fund one excursion on old roads."""

from argparse import ArgumentParser
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import sys


def solid_squares(agent, mask):
    result = []
    mask = agent.race_pickups_under_score(mask)
    for box in agent.component_boxes(mask):
        l, t, r, b = box
        w, h = r - l, b - t
        cx, cy = (l + r) // 2, (t + b) // 2
        if (
            5 <= w <= 10
            and 5 <= h <= 10
            and abs(w - h) <= 2
            and mask.crop((cx - 2, cy - 2, cx + 2, cy + 2)).getextrema() == (255, 255)
        ):
            result.append(box)
    return result


def agreed(box, previous, shift):
    l, t, r, b = box
    return any(
        abs(pl - l) <= 2
        and abs(pr - r) <= 2
        and abs(pt + shift - t) <= 2
        and abs(pb + shift - b) <= 2
        for pl, pt, pr, pb in previous
    )


def pairs(squares, prior, speed, cadence, center):
    for a, b in combinations(squares, 2):
        lead, tail = sorted((a, b), key=lambda box: -box[1])
        if lead[1] < tail[3] or lead[1] - tail[3] > cadence * (speed + 6) + 16:
            continue
        if min(lead[2], tail[2]) <= max(lead[0], tail[0]):
            continue
        if not (
            min(lead[0], tail[0]) > center + 15 or max(lead[2], tail[2]) < center - 15
        ):
            continue
        shift = cadence * speed
        if not agreed(lead, prior, shift):
            continue
        # A square that entered from above may have no prior whole silhouette.
        if tail[3] > shift + 2 and not agreed(tail, prior, shift):
            continue
        yield lead, tail


def crossing(lead, plan, xy, cadence, speed, stripe, reach):
    x, y = xy
    outside = 0
    for tick, move in enumerate(plan["moves"], cadence + 1):
        x, y = reach.translate(x, y, move)
        outside += abs(x - stripe) > 7
        l, t, r, b = lead
        if min(x + 8, r) > max(x - 8, l) and min(y + 8, b + tick * speed) > max(
            y - 8, t + tick * speed
        ):
            return dict(tick=tick, off_stripe=outside, center=[x, y])


def measure(race, agent, reach):
    raw = reach.read(race / "practice.json")
    assert raw["notebook_sha256"] == reach.read(reach.HERE / "release.json")["notebook"]
    audit = reach.read(race.parent / "trial-audit.json")
    assert (
        audit["complete"] and audit["turns"] == 599 and audit["camera_frames"] == 2396
    )
    old_marks = []
    old_squares = []
    seen = []
    count = 0
    geometric = 0
    for row, unpack in reach.load_packets(race):
        obs = unpack()
        count += 1
        cadence = obs.info["grid_frames"]
        assert cadence == 4
        colors = agent.race_colors(agent.track_image(obs.image))
        marks = agent.road_marks(colors.hazards)
        squares = solid_squares(agent, colors.pickups)
        match = agent.road_shift(old_marks, marks, cadence, 256)
        previous = old_squares
        old_marks, old_squares = marks, squares
        if not match or match[1] < 2 or len(squares) < 2:
            continue
        speed = match[0]
        car = agent.track_player(colors.car, colors.filled)
        stripe = agent.scoring_stripe_center(colors.line)
        if not car or stripe is None:
            continue
        queue = [
            reach.accepted(obs.program, f)
            for f in range(obs.frame, obs.frame + cadence)
        ]
        if any(k not in reach.KEYS for k in queue):
            continue
        x, y = car[:2]
        for k in queue:
            x, y = reach.translate(x, y, reach.KEYS.index(k))
        budget = agent.racing_detour_budget(car[2])
        for lead, tail in pairs(squares, previous, speed, cadence, stripe):
            geometric += 1
            # Give this preliminary search only the harder cases where the
            # current reserve estimate prices even the nearest contact column.
            near = tail[0] - 7 if tail[0] > stripe else tail[2] + 6
            if agent.racing_detour_ticks(x, near, stripe) <= budget:
                continue
            fringe = agent.confirmed_road_edges(colors.hazards, colors.mixed)
            committed, route = reach.safe_paths(fringe, car, queue, speed, tail, stripe)
            if not all(s["clear"] for s in committed):
                continue
            first = (
                crossing(lead, route, (x, y), cadence, speed, stripe, reach)
                if route
                else None
            )
            confirmed = bool(
                first
                and first["off_stripe"] <= budget
                and 0 < route["ticks_from_picture"] - first["tick"] <= cadence
            )
            queued_cost = sum(abs(t["center"][0] - stripe) > 7 for t in committed)
            seen.append(
                dict(
                    frame=obs.frame,
                    image=row["image"],
                    car=list(car),
                    speed=speed,
                    stripe=stripe,
                    lead=list(lead),
                    tail=list(tail),
                    budget=budget,
                    first=first,
                    route=route,
                    possible=confirmed,
                    off_stripe_in_queue=queued_cost,
                    including_queue=bool(
                        confirmed and queued_cost + first["off_stripe"] <= budget
                    ),
                )
            )
    assert count == 599
    return dict(
        seed=raw["practice_racing_layout"]["seed"],
        turns=count,
        geometry_pairs=geometric,
        checked=len(seen),
        possible=sum(e["possible"] for e in seen),
        including_queue=sum(e["including_queue"] for e in seen),
        events=seen,
    )


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for k in ("archive", "study", "driver", "kit", "output"):
        parser.add_argument(k, type=Path)
    parser.add_argument("--check", action="store_true")
    a = parser.parse_args()
    sys.path[:0] = [str(p.resolve()) for p in (a.study, a.driver, a.kit)]
    import agent, reach

    assert (
        sha256(Path(agent.__file__).read_bytes()).hexdigest()
        == reach.read(reach.HERE / "builds.json")["control"]["agent"]
    )
    seeds = reach.read(reach.HERE.parent / "before-the-descent/courses.json")["unseen"]
    out = {}
    for name, seed in seeds.items():
        parent = a.archive / "roads" / name
        if not reach.read(parent / "trial-audit.json")["complete"]:
            parent = a.archive / "repeat" / name
        out[name] = measure(parent / (name + "-trial"), agent, reach)
        row = out[name]
        assert row["seed"] == seed
        print(seed, row["geometry_pairs"], row["checked"], row["possible"], flush=True)
    if a.check:
        assert out == reach.read(a.output)
    else:
        a.output.write_text(json.dumps(out, indent=2) + "\n")
