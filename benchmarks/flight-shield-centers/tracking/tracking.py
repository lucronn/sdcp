"""Check the original organizer frames and compare each player's commands on the same camera."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
import math
from pathlib import Path
from runpy import run_path
from statistics import median
import sys
import tarfile

import numpy as np

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
SELECTED = BENCH / "maze-reserves/harvest-step"
EARLIER = HERE.parent / "approach"


def read(path):
    return json.loads(path.read_bytes())


def verify_kit(kit):
    files = read(BENCH / "submission-output/public-roster/hosted-linux/inputs.json")["files"]
    assert len(files) == 102
    for name, digest in files.items():
        assert sha256((kit / name).read_bytes()).hexdigest() == digest


def load_agent(folder, pin, alias):
    source = folder / "agent.py"
    assert sha256(source.read_bytes()).hexdigest() == pin["agent"]
    spec = spec_from_file_location(alias, source)
    module = module_from_spec(spec)
    sys.modules[alias] = module
    spec.loader.exec_module(module)
    return module


def game_bytes(path, arm):
    data = {}
    photos = {}
    with tarfile.open(path) as archive:
        for item in archive:
            if not item.name.startswith(arm + "/"):
                continue
            name = item.name[len(arm)+1:]
            if name.startswith("pictures/"):
                key = Path(name).stem
                raw = archive.extractfile(item).read()
                assert sha256(raw).hexdigest() == key
                photos[key] = raw
            elif name in ("pictures.json", "turns.jsonl", "camera-requests.jsonl", "practice.json"):
                data[name] = archive.extractfile(item).read()
    return data, photos


def load_original(cache, case):
    pins = read(EARLIER / "archives.json")
    fetch = run_path(str(BENCH / "maze-reserves/visible-charge/last-point/kaggle/records.py"))["require_asset"]
    name = ("mac-" if case == "d" else "ubuntu-") + case + ".tar.gz"
    path = fetch(cache, pins["release"], name, pins["files"])
    data, photos = game_bytes(path, case + "-selected")
    practice = json.loads(data["practice.json"])
    expected = read(EARLIER / (case + ".json"))["selected"]
    assert practice["notebook_sha256"] == expected["notebook"] and practice["seed"] == expected["seed"]
    assert expected["clean_clock"] and expected["clean_receipts"] == 423
    return decode(data, photos)


def decode(data, photos):
    from gga.protocol import Observation

    packets = json.loads(data["pictures.json"])
    contexts = [json.loads(line) for line in data["camera-requests.jsonl"].splitlines()]
    turns = [json.loads(line) for line in data["turns.jsonl"].splitlines()]
    assert len(turns) == 424
    shots = {}
    rows = []
    for i, (p, ctx, row) in enumerate(zip(packets, contexts, turns, strict=True), 1):
        frame = i * 4
        assert frame == p["frame"] == ctx["frame"] == row["frame"]
        assert p["image"] == row["image_sha256"] and len(photos[p["image"]]) == row["image_bytes"]
        assert not ctx["history"] and len(p["recent"]) == 4 and p["recent"][-1][1] == p["image"]
        assert (ctx["fields"]["last_action"] or {}) == (row["previous"] or {})
        if i > 1:
            ack = row["previous"]
            assert ack["ok"] and ack["tool"] == turns[i-2]["tool"] and ack["frame"] == frame
            assert frame - 4 < ack["run_frame"] <= ack["received_frame"] <= frame
            assert not any(ack.get(k) for k in ("dropped", "replaced", "error", "notice", "refused"))
        recent = []
        for tick, (seconds, key) in enumerate(p["recent"], frame - 3):
            assert round(seconds * 20) == tick
            shots[tick] = photos[key]
            recent.append((seconds, photos[key]))
        obs = Observation(photos[p["image"]], p["seconds"], frame=frame, frames=recent,
                          held=p["held"], **ctx["fields"])
        assert (obs.info["width"], obs.info["height"], obs.info["grid_frames"], obs.info["fps"]) == (1600, 1000, 4, 20)
        rows.append((obs, row))
    assert len(shots) == 1696
    return rows, shots


def cockpit(jpeg, around, radius):
    """Follow the white center at native resolution, independently of both pointer guesses."""
    from jpeg_rows import read_rectangle
    from mask_windows import trace_components

    left = max(0, min(1480, round(around[0]) - 60))
    top = max(0, min(780, round(around[1]) - 60))
    image = read_rectangle(jpeg, 1600, 1000, 1, (left, top, left+120, top+120))
    if image is None:
        raise RuntimeError("The original-size JPEG reader is required")
    rgb = np.asarray(image, dtype=np.int16)
    red, green, blue = rgb.transpose(2, 0, 1)
    bright = (rgb.min(axis=2) >= 180) & (np.ptp(rgb, axis=2) <= 55)
    wings = (red - green > 45) & (abs(green - blue) < 28)
    boxes = trace_components(bright.tobytes(), 120, 120, 1)
    if boxes is None:
        raise RuntimeError("The installed connected-component reader is required")
    candidates = []
    for x, y, right, bottom in boxes:
        if not (26 <= right-x <= 39 and 17 <= bottom-y <= 28):
            continue
        if not 290 <= bright[y:bottom, x:right].sum() <= 640:
            continue
        cx, cy = (x+right)/2, (y+bottom)/2
        point = (left + cx, top + cy)
        if math.dist(around, point) > radius:
            continue
        col, row = int(cx), int(cy)
        if not (24 <= col <= 96 and 28 <= row <= 91):
            continue
        strip = wings[:, col-24:col+25]
        if min(strip[row-28:row-6].sum(), strip[row+6:row+29].sum()) >= 180:
            candidates.append(point)
    if len(candidates) == 1:
        return candidates[0]


def follow(shots, frame, origin, lead):
    start = cockpit(shots[frame], origin, 13)
    if start is None:
        return None, "unclear_start"
    path = [start]
    end = math.ceil(lead*20)
    for tick in range(frame+1, frame+end+1):
        if tick not in shots:
            return None, "end_of_camera"
        point = cockpit(shots[tick], path[-1], 29)
        if point is None:
            return None, "lost_or_ambiguous"
        path.append(point)
    # The original 0.18, 0.38 and 0.58 second offsets fall between two 20 fps frames.
    weight = lead*20 - (end-1)
    position = tuple((1-weight)*a + weight*b for a, b in zip(path[-2], path[-1]))
    return (position, path), None


def forecast(agent, obs, row):
    start = {}
    original = agent.pointer_positions

    def trace(request, point, *, decoded=None):
        start["origin"] = point
        start["ship"] = agent.last_ship
        return original(request, point, decoded=decoded)

    agent.pointer_positions = trace
    try:
        reply = agent.step(obs, [])
    finally:
        agent.pointer_positions = original
    assert (reply.tool, reply.params) == (row["tool"], row["params"]), obs.frame
    if len(reply.params.get("steps", [])) != 4:
        return None
    x, y = start["origin"]
    ship = start["ship"]
    distance = math.dist((x/1600, y/1600), (ship[0]/200, ship[1]/200)) if ship else 0
    lead = .18 if distance < .12 else .38 if distance < .25 else .58
    return (x, y), lead

def same_controls(row, action):
    """Allow only x and y in an already moving four-frame pointer sequence to change."""
    assert row["tool"] == action.tool
    if action.params == row["params"]:
        return False
    assert action.tool == "sequence"
    assert row["params"].keys() == action.params.keys() == {"steps"}
    steps = action.params["steps"]
    assert len(steps) == 4
    for old, new in zip(row["params"]["steps"], steps, strict=True):
        assert new.keys() == old.keys()
        assert all(new[k] == old[k] for k in new if k not in ("x", "y"))
        assert 0 <= new["x"] < 1600 and 0 <= new["y"] < 900
    return True


def errors(items, key):
    values = sorted(item[key] for item in items)
    return dict(median=round(median(values), 3), p90=round(values[math.ceil(.9*len(values))-1], 3),
                within_15=sum(x <= 15 for x in values))


def summarize(items):
    return dict(readable=len(items), changed=sum(item["changed"] for item in items),
                selected=errors(items, "selected_error"), trial=errors(items, "trial_error"))


def measure(rows, shots, selected, trial):
    samples = []
    changed = []
    exclusions = Counter()
    for obs, row in rows:
        prediction = forecast(selected, obs, row)
        reply = trial.step(obs, [])
        adjusted = same_controls(row, reply)
        if adjusted:
            changed.append(obs.frame)
        if prediction is None:
            assert not adjusted
            exclusions["without_four_positions"] += 1
            continue
        origin, lead = prediction
        target, reason = follow(shots, obs.frame, origin, lead)
        if reason:
            exclusions[reason] += 1
            continue
        future, path = target
        original = row["params"]["steps"][0]
        revised = reply.params["steps"][0]
        old = [original["x"], original["y"]]
        new = [revised["x"], revised["y"]]
        samples.append(dict(frame=obs.frame, lead=lead, changed=adjusted, origin=origin,
                            selected=old, trial=new, picture=row["image_sha256"], centers=path,
                            future=[round(v, 2) for v in future],
                            selected_error=math.dist(old, future), trial_error=math.dist(new, future)))
    assert len(samples) + sum(exclusions.values()) == len(rows)
    return samples, changed, dict(exclusions)


def report(cache, case, selected, trial):
    rows, shots = load_original(cache, case)
    earlier, later = selected.Agent(), trial.Agent()
    try:
        samples, changed, exclusions = measure(rows, shots, earlier, later)
    finally:
        for player in (earlier, later):
            if player.frame_decoder is not None:
                player.frame_decoder.shutdown()
    if not samples:
        raise ValueError("No independently measurable forecasts")
    summary = summarize(samples)
    old, new = summary["selected"], summary["trial"]
    checks = dict(coverage=summary["readable"] >= 100,
                  median=new["median"] <= old["median"] * .9,
                  tail=new["p90"] <= old["p90"] * 1.05,
                  close=new["within_15"] >= old["within_15"])
    intervals = {str(lead): summarize([s for s in samples if s["lead"] == lead])
                 for lead in sorted({s["lead"] for s in samples})}
    first = next((s for s in samples if s["changed"]), None)
    for s in samples:
        for key in ("selected_error", "trial_error"):
            s[key] = round(s[key], 4)
    return dict(course=case, controls=len(rows), camera_frames=len(shots), following_receipts=len(rows)-1,
                changed_replies=len(changed), first_changed_frame=changed[0] if changed else None,
                exclusions=exclusions, all_leads=summary, by_lead=intervals,
                first_measured_change=first, checks=checks, passed=all(checks.values()), samples=samples)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("course", choices=("d", "g", "h"))
    for name in ("cache", "kit", "selected", "trial"):
        parser.add_argument(name, type=lambda value: Path(value).resolve())
    parser.add_argument("--samples", type=Path, help="Write one readable track per line")
    if not __debug__:
        parser.error("Run the verifier with assertions enabled")
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    verify_kit(args.kit)
    parent = read(SELECTED / "package.json")
    child = read(HERE / "package.json")
    assert parent["source"] == child["parent"] == read(SELECTED / "selection.json")["source"]
    sys.path[:0] = [str(args.selected), str(args.kit)]
    selected = load_agent(args.selected, parent, "selected_pilot")
    trial = load_agent(args.trial, child, "trial_pilot")
    result = report(args.cache, args.course, selected, trial)
    samples = result.pop("samples")
    raw = "".join(json.dumps(row, separators=(",", ":"), allow_nan=False) + "\n" for row in samples)
    result["samples_sha256"] = sha256(raw.encode()).hexdigest()
    if args.samples:
        args.samples.write_bytes(raw.encode())
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
