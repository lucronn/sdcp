"""Trace the two blue squares across the archived cameras and search the pictured road."""
from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
import json
from math import ceil, floor
from pathlib import Path
import sys
from types import SimpleNamespace

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "visible-cap"))
from race_packets import CATALOG, restore

# Each pair is identified on a published decision picture. All earlier/later
# matches require the measured scroll and agree with the projected box edges.
REFERENCES = {"first-life": 864, "second-life": 1744}
MOVES = ((0, 0), (-6, 0), (6, 0), (0, -6), (0, 6))
KEYS = ([], ["ArrowLeft"], ["ArrowRight"], ["ArrowUp"], ["ArrowDown"])


def read(path):
    return json.loads(path.read_bytes())


def load_packets(folder):
    @lru_cache(maxsize=256)
    def photo(key):
        raw = (folder / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(raw).hexdigest() == key
        return raw

    catalog = None
    for line in (folder / "packets.jsonl").read_bytes().splitlines():
        row = json.loads(line)
        catalog = row.get(CATALOG, catalog)
        yield row, lambda r=row, c=catalog: SimpleNamespace(**restore(r, c, photo))


def accepted(program, frame):
    active = [s["keys"] for s in program if s["start_frame"] <= frame < s["end_frame"]]
    assert len(active) <= 1
    return active[0] if active else []


def translate(x, y, move):
    dx, dy = MOVES[move]
    return min(247, max(8, x + dx)), min(249, max(8, y + dy))


def projected_clearance(mask, speed):
    # Conservative 18-by-18 footprint with an extra row for fractional scroll.
    # Check both adjacent integer rows and the whole pictured footprint.
    ink = np.pad(np.asarray(mask, dtype=bool).astype(np.int32), ((1, 0), (1, 0)))
    summed = ink.cumsum(0).cumsum(1)
    def clear(x, y, elapsed):
        top, bottom = floor(y - elapsed * speed) - 9, ceil(y - elapsed * speed) + 9
        left, right = x - 9, x + 9
        if min(top, left) < 0 or right > mask.width or bottom > mask.height:
            return False
        return not (summed[bottom,right] - summed[top,right] - summed[bottom,left] + summed[top,left])

    return clear


def safe_paths(mask, car, queue, speed, box, stripe):
    clear = projected_clearance(mask, speed)
    x, y = car[:2]
    queued = []
    for tick, keys in enumerate(queue, 1):
        x, y = translate(x, y, KEYS.index(keys))
        queued.append(dict(center=[x, y], clear=clear(x, y, tick)))
    # At a given time and center, lower time off stripe and fewer input ticks
    # dominate. Keep their path so every claimed route can be replayed.
    frontier = {(x, y): (0, 0, b"")}
    best = None
    left, top, right, bottom = box
    final_tick = ceil((249 + 8 - top) / speed)
    for t in range(len(queue) + 1, final_tick + 1):
        next_positions = {}
        surface_y = t * speed
        for (x, y), (outside, moves, path) in frontier.items():
            for move in range(len(MOVES)):
                nx, ny = translate(x, y, move)
                if not clear(nx, ny, t):
                    continue
                cost = outside + int(abs(nx - stripe) > 7), moves + int(bool(move)), path + bytes([move])
                # At least four pixels of overlap on both axes, including the
                # less favorable adjacent integer position of the moving square.
                overlap_x = min(nx + 8, right) - max(nx - 8, left)
                overlap_y = min(ny + 8, bottom + floor(surface_y)) - max(ny - 8, top + ceil(surface_y))
                if overlap_x >= 4 and overlap_y >= 4:
                    rank = (cost[0], t, cost[1], cost[2])
                    if best is None or rank < best[0]:
                        best = rank, [nx, ny]
                    continue
                if best is not None and cost[0] > best[0][0]:
                    continue
                pos = nx, ny
                prior = next_positions.get(pos)
                if prior is None or cost < prior:
                    next_positions[pos] = cost
        frontier = next_positions
    route = None
    if best:
        (outside, tick, _, path), center = best
        route = dict(moves=list(path), ticks_from_picture=tick, contact_center=center, off_stripe_ticks=outside)
    return queued, route


def approaches(folder):
    import agent
    assert read(folder / "practice.json")["notebook_sha256"] == read(HERE / "release.json")["notebook"]
    turns = {t["frame"]: t for t in map(json.loads, (folder / "turns.jsonl").read_bytes().splitlines())}
    results = {}
    for life, reference in REFERENCES.items():
        observations = {}
        for row, unpack in load_packets(folder):
            frame = row["frame"]
            if not reference-32 <= frame <= reference+20:
                continue
            obs = unpack()
            colors = agent.race_colors(agent.track_image(obs.image))
            marks = agent.road_marks(colors.hazards)
            if frame not in (reference-32,):
                speed = agent.road_shift(previous_marks, marks, 4, 256)
            else:
                speed = None
            previous_marks = marks
            car = agent.track_player(colors.car, colors.filled)
            if not car or not speed or not 6 <= speed[0] <= 9:
                continue
            squares = [b for b in agent.component_boxes(agent.race_pickups_under_score(colors.pickups))
                       if 5 <= b[2]-b[0] <= 10 and 5 <= b[3]-b[1] <= 10]
            observations[frame] = obs, colors, car, speed, squares
        anchors = sorted([b for b in observations[reference][4] if 174 <= b[0] <= 178],
                         key=lambda b:-b[1])
        assert len(anchors) == 2
        rows = []
        for frame, (obs, colors, car, speed, squares) in observations.items():
            stripe = agent.scoring_stripe_center(colors.line)
            if stripe is None:
                continue
            queue = [accepted(obs.program, f) for f in range(frame, frame+4)]
            for name, anchor in zip(("leading", "trailing"), anchors, strict=True):
                # At the top edge count only ink that is actually visible. A
                # partial square can qualify only if the pictured part suffices.
                y = max(0, anchor[1] + (frame-reference)*speed[0])
                if anchor[3] + (frame-reference)*speed[0] < 4:
                    continue
                matches = [b for b in squares if abs(b[0]-anchor[0])<=1 and abs(b[1]-y)<=2]
                if not matches:
                    continue
                assert len(matches)==1
                box = list(matches[0])
                fringe = agent.confirmed_road_edges(colors.hazards, colors.mixed)
                queued, route = safe_paths(fringe, car, queue, speed[0], box, stripe)
                t = turns[frame]
                rows.append(dict(frame=frame, target=name, box=box, image=t["image_sha256"],
                                 car=list(car), scroll=list(speed), stripe=stripe, queue=queue,
                                 committed_path=queued, route=route, ordinary=[t["tool"], t["params"]]))
        results[life] = rows
    return results


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("race","entrant","kit"):
        cli.add_argument(name,type=Path)
    cli.add_argument("--check",action="store_true")
    a = cli.parse_args()
    sys.path[:0] = [str(a.entrant.resolve()), str(a.kit.resolve())]
    data = approaches(a.race)
    output = HERE / "approaches.json"
    if a.check:
        assert data == read(output)
    else:
        output.write_text(json.dumps(data, indent=2)+"\n")
    for life, rows in data.items():
        for row in rows:
            r = row["route"]
            print(life,row["frame"],row["target"],row["scroll"],sum(not s["clear"] for s in row["committed_path"]),
                  (r["off_stripe_ticks"], r["ticks_from_picture"], r["moves"]) if r else None)
