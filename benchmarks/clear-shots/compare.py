"""Audit the live test using wire requests, organizer receipts and displayed lamp changes."""
from argparse import ArgumentParser
from collections import Counter
from functools import partial
from hashlib import sha256
from io import BytesIO
from math import dist
from pathlib import Path
from runpy import run_path
import sys
from zlib import crc32

import numpy as np
from PIL import Image


def require(value, reason):
    if not value:
        raise ValueError(reason)


def lamp(rgb):
    r, g, b = rgb
    if min(rgb) > 215:
        return "H"
    if r > 200 and g > 145 and b < 125:
        return "M"
    if r > 175 and g < 130 and b > 160:
        return "F"
    if max(rgb) < 130:
        return "."
    raise ValueError("Unclear lamp")


def circle(mask, y0, y1):
    y, x = np.nonzero(mask[y0:y1])
    require(len(x) > 200, "Missing moving object")
    width, height = int(x.max() - x.min() + 1), int(y.max() - y.min() + 1)
    require(abs(width - height) <= 4, "Distorted object")
    return dict(x=int(x.max() + x.min() + 1) / 2, y=y0 + int(y.min() + y.max() + 1) / 2,
                radius=(width + height) / 4)


def point(obj):
    return [obj["x"], obj["y"]]


def photograph(jpeg):
    with Image.open(BytesIO(jpeg)) as image:
        require(image.size == (640, 400), "Unexpected viewport")
        if image.getpixel((8, 8))[1] > 40:
            return dict(title=True, marks="", objects=None)
        marks = "".join(lamp(image.getpixel((60 + 40 * i, 32))) for i in range(14)).rstrip(".")
        require("." not in marks, "Gap in the lamp row")
        rgb = np.asarray(image, dtype=np.int16)
    r, g, b = rgb.transpose(2, 0, 1)
    red = r - np.maximum(g, b) > 95
    green = g - np.maximum(r, b) > 65
    scene = dict(title=False, marks=marks, objects=None)
    if not red[48:].any() and not green[48:].any():
        return scene
    targets = [circle(red, 48, 210), circle(red, 210, 400)]
    big, small = sorted(targets, key=lambda obj: obj["radius"], reverse=True)
    shield = circle(green, 48, 400)
    require(24 <= big["radius"] <= 28 and 13 <= small["radius"] <= 17
            and 11 <= shield["radius"] <= 15, "Unclear target sizes")
    gap = dist(point(big), point(shield))
    require(gap < 3 or gap > 40, "Unclear shield position")
    require(dist(point(small), point(shield)) > 30, "No separate clear target")
    scene.update(objects=dict(big=big, small=small, shield=shield), blocked=gap < 3)
    return scene


def course(frames):
    """Derive windows from the displayed objects and irreversible lamp transitions."""
    timeline = []
    marks = ""
    first = None
    for tick, scene in frames.items():
        if scene["marks"] != marks:
            require(first and scene["marks"].startswith(marks) and len(scene["marks"]) == len(marks) + 1
                    and not scene["objects"], f"Unexplained lamp change at {tick}")
            marks = scene["marks"]
            timeline.append(dict(lane=len(marks), first_frame=first, first_lit=tick, result=marks[-1],
                                 blocked=frames[first]["blocked"], picture=scene["picture"]))
            first = None
        if scene["objects"]:
            first = first or tick
            require(scene["blocked"] == frames[first]["blocked"], "Shield changed lanes")
    require(len(timeline) == 14 and not first, "Unfinished course")
    ordinary = [event["lane"] for event in timeline if not event["blocked"]]
    require(ordinary == [3, 7, 10, 13], "Incorrect shield layout")
    return timeline


def shot(row, frames, timeline):
    request = row["frame"]
    applied = row["delivery"]["applied"]
    lane = len(frames[request]["marks"]) + 1
    require(lane <= len(timeline) and frames[request]["objects"], f"Shot outside a window at {request}")
    event = timeline[lane - 1]
    lit = event["first_lit"]
    require(request < row["delivery"]["run_frame"] <= row["delivery"]["received_frame"] <= applied
            and lit in (applied, applied + 1) and frames[lit + 1]["marks"] == frames[lit]["marks"],
            f"Unconfirmed shot at {request}")
    before = frames[lit - 1]["objects"]
    click = [row["params"]["x"], row["params"]["y"]]
    require(before and frames[request]["marks"] == frames[lit - 1]["marks"], "Missing pre-click picture")
    target = min(("big", "small"), key=lambda name: dist(click, point(before[name])))
    previous = point(frames[request]["objects"][target])
    last = point(before[target])
    hit = event["result"] == "H"
    if hit:
        require(dist(last, click) <= before[target]["radius"] + 2 and last != previous
                and dist(click, point(before["shield"])) > before["shield"]["radius"]
                and (not event["blocked"] or target == "small"), "Unsupported hit")
    return dict(event, request=request, point=click, **row["delivery"], verified=hit,
                target=target, center=previous, last_center=last, before=frames[lit - 1]["picture"])


def results(rows, frames):
    clicks = [row for row in rows if row["tool"] == "click"]
    if not clicks:
        require(all(scene["title"] for scene in frames.values()), "Unexpected automatic opening")
        return dict(opening=None, shots=[], timeline=[], verified=0, lamps="", forbidden=0,
                    blocked_hits=0, ordinary_hits=0)
    start, *attempts = clicks
    request = start["frame"]
    applied = start["delivery"]["applied"]
    first = next((tick for tick, scene in frames.items() if not scene["title"]), None)
    xy = [start["params"]["x"], start["params"]["y"]]
    require(request < start["delivery"]["run_frame"] <= start["delivery"]["received_frame"] <= applied
            and first in (applied, applied + 1) and dist(xy, [320, 210]) < 40
            and all(scene["title"] == (tick < first) for tick, scene in frames.items()),
            "Missing opening response")
    opening = dict(request=request, **start["delivery"], point=xy, first_play_frame=first,
                   verified=True, first_play_picture=frames[first]["picture"])
    timeline = course(frames)
    shots = [shot(row, frames, timeline) for row in attempts]
    lamps = frames[len(frames)]["marks"]
    require([s["lane"] for s in shots if s["verified"]] ==
            [i + 1 for i, mark in enumerate(lamps) if mark == "H"], "Inconsistent hits")
    return dict(opening=opening, shots=shots, timeline=timeline, verified=lamps.count("H"),
                lamps=lamps, forbidden=lamps.count("F"),
                blocked_hits=sum(e["blocked"] and e["result"] == "H" for e in timeline),
                ordinary_hits=sum(not e["blocked"] and e["result"] == "H" for e in timeline))


def verify(folder, case, notebook, boards, camera):
    game, official = boards.clock(folder, case, notebook)
    rows, frames, readings = [], {}, {}
    pointer = None
    steps = game["steps"]
    for tick, (row, _, packet, _, _) in zip(range(4, steps * 4 + 1, 4), camera(folder, steps), strict=True):
        info = packet["info"]
        require([info["width"], info["height"]] == case["viewport"] and info["fps"] == 20
                and info["grid_frames"] == 4 and all(info[k] == case[k] for k in ("controls", "description"))
                and not {"game_id", "title", "genre"}.intersection(info), "Unexpected game brief")
        require(tick == packet["frame"] and packet["elapsed_s"] == tick / 20
                and [t for t, _ in packet["frames"]] == [i / 20 for i in range(tick - 3, tick + 1)]
                and packet["frames"][-1][1] == packet["image"] and len(packet["image"]) == row["image_bytes"],
                f"Incomplete camera packet at {tick}")
        boards.receipt(packet, rows[-1] if rows else None)
        require(packet["held"]["pointer"] == pointer, "Pointer did not reach request")
        if rows and rows[-1]["tool"] == "click":
            # The organizer counts receipt before the decision grid applies the input.
            # Read both clocks, then require the picture to confirm the delivered step.
            ack = packet["last_action"]
            step, = (item for item in packet["program"] if item["buttons"])
            require(step["start_frame"] == ack["frame"] == tick, "Wrong click program start")
            rows[-1]["delivery"] = dict(run_frame=ack["run_frame"], received_frame=ack["received_frame"],
                                         applied=step["start_frame"])
        if not rows:
            require(not any(packet["held"].values()) and not packet["program"], "Busy at first decision")
        action, params = row["tool"], row["params"]
        if action == "click":
            require(params.keys() <= {"x", "y", "button"} and params.get("button", "left") == "left"
                    and type(params["x"]) is type(params["y"]) is int
                    and 0 <= params["x"] < 640 and 0 <= params["y"] < 400 and tick < steps * 4
                    and not packet["held"]["buttons"] and not packet["program_left_s"], "Invalid click")
            pointer = [params["x"], params["y"]]
        else:
            require(action == "skip" and not params, "Wrong tool")
        for seconds, jpeg in packet["frames"]:
            key = sha256(jpeg).hexdigest()
            if key not in readings:
                readings[key] = dict(photograph(jpeg), picture=key)
            frames[round(seconds * 20)] = readings[key]
        rows.append(row)
    calls = Counter(row["tool"] for row in rows)
    require(calls["skip"] == official["cadence_stats"]["skipped"]
            and game["frame_hashes"] == dict(frames=steps, jpeg_bytes=sum(r["image_bytes"] for r in rows)),
            "Inconsistent action or camera totals")
    card = dict(notebook=notebook, seed=case["seed"], steps=steps, pictures=len(frames), receipts=steps - 1,
                browser=official["render_stats"]["browser"], first=frames[1]["picture"], calls=dict(calls),
                longest_ms=max(row["relay_ms"] for row in rows), input_timeouts=official["render_stats"]["input_timeouts"],
                evidence={key: boards.digest(folder / key) for key in boards.FILES}, **results(rows, frames))
    return card, rows, frames


def compare(lab, benchmarks):
    from kaggle_evaluation.core.relay import Client

    fixture = run_path(str(Path(__file__).with_name("play.py")))
    sys.path.insert(0, str(benchmarks / "board-starts"))
    import compare as boards

    plan = boards.read(lab / "freeze.json")
    require(all(plan[k] == value for k, value in fixture["sources"](benchmarks).items())
            and plan["notebooks"]["parent"] == fixture["PARENT"] != plan["notebooks"]["trial"]
            and set(plan["cases"]) == {"icon", "word"}, "Different experiment")
    reader = run_path(str(benchmarks / boards.CAMERA))["camera_turns"]
    camera = partial(reader, serialize=partial(Client.serialize_request, None))
    games, prefixes = {}, {}
    for name, case in plan["cases"].items():
        pair, rows, frames = {}, {}, {}
        config = fixture["layout"](name)
        require(case["game"] == "aim" and case["date"] == fixture["DATE"] and case["salt"] == fixture["SALT"]
                and case["seed"] == crc32((case["salt"] + ":aim").encode())
                and all(case[k] == config[k] for k in ("controls", "description"))
                and case["viewport"] == [640, 400] and case["seconds"] == 30, "Different course")
        for role in ("parent", "trial"):
            folder = lab / "pairs" / (name + "-" + role) / "game"
            pair[role], rows[role], frames[role] = verify(folder, case, plan["notebooks"][role], boards, camera)
        require(all(pair["trial"][k] == pair["parent"][k] for k in ("seed", "first", "steps", "browser")),
                "Different openings")
        for old, new in zip(rows["parent"], rows["trial"], strict=True):
            tick = old["frame"]
            require(all(frames["parent"][i]["picture"] == frames["trial"][i]["picture"]
                        for i in range(tick - 3, tick + 1)), "Different pictures before change")
            if (old["tool"], old["params"]) != (new["tool"], new["params"]):
                break
        prefixes[name] = tick
        games[name] = pair
        print(name, pair["parent"]["verified"], pair["trial"]["verified"], "matching pictures", tick)
    totals = {key: sum(run[key] for pair in games.values() for run in pair.values())
              for key in ("steps", "pictures", "receipts", "input_timeouts")}
    require(tuple(totals.values()) == (596, 2384, 592, 0), "Incomplete comparison")
    passed = (all(pair["trial"]["verified"] >= 12 and not pair["trial"]["forbidden"]
                  for pair in games.values()) and games["icon"]["parent"]["opening"] is not None
              and games["icon"]["trial"]["verified"] > games["icon"]["parent"]["verified"])
    return dict(freeze_sha256=boards.digest(lab / "freeze.json"), games=games, totals=totals,
                matching_pictures=prefixes, passed=passed)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("lab", "benchmarks", "kit", "output"):
        cli.add_argument(field, type=Path)
    args = cli.parse_args()
    if not __debug__:
        cli.error("Use assertions")
    sys.path.insert(0, str(args.kit.resolve()))
    report = compare(args.lab.resolve(), args.benchmarks.resolve())
    from play import save
    save(args.output, report)
    if not report["passed"]:
        raise SystemExit("Course thresholds missed")
