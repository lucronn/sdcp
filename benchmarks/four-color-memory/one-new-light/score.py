"""Independently count photographed levels, cue changes and accepted pad clicks."""

import json
from hashlib import sha256
from itertools import groupby, pairwise
from pathlib import Path
from statistics import median

from PIL import Image, ImageStat

HERE = Path(__file__).resolve().parent
PADS = ("top left", "top right", "bottom left", "bottom right")


def read(path):
    return json.loads(path.read_bytes())


def expected_ticks(seconds):
    if type(seconds) is not int or seconds < 1:
        raise ValueError("Game duration must be a positive whole number of seconds")
    last = seconds * 20 - 4
    return list(range(1,last+1)), list(range(4,last+1,4))


def read_game(folder, description="Watch the new color flash each round. Repeat the entire growing sequence from the beginning.",
              controls="Press any key to start. Click the colored pads in order.", *, seconds=30, verified_frames=None):
    packets = read(folder / "pictures.json")
    turns = [
        json.loads(line) for line in (folder / "turns.jsonl").read_bytes().splitlines()
    ]
    frames = [(round(s * 20), key) for packet in packets for s, key in packet["recent"]]
    if verified_frames is not None:
        frames = verified_frames
    expected_frames, expected_turns = expected_ticks(seconds)
    assert [tick for tick, _ in frames] == expected_frames
    ticks = [t["frame"] for t in turns]
    assert [p["frame"] for p in packets] == ticks
    if verified_frames is None:
        assert ticks == expected_turns
    else:
        assert ticks == sorted(set(ticks)) and set(ticks).issubset(expected_turns)
    assert all(
        p["image"] == t["image_sha256"] == p["recent"][-1][1]
        for p, t in zip(packets, turns)
    )
    info = packets[0]["info"]
    assert not {"title", "game_id", "genre"}.intersection(info)
    assert info["controls"] == controls
    assert info["description"] == description
    practice = read(folder / "practice.json")
    (game,) = read(folder / "gga_run_details.json")["per_game_results"]
    assert game["status"] == "ok" and not any(
        game["render_stats"][k]
        for k in (
            "input_timeouts",
            "hangs",
            "relaunch_reasons",
            "reader_lost",
            "observer_failures",
            "wall_capped_s",
        )
    )
    assert game["elapsed_s"] == seconds and game["picture_stats"]["drawn"] == seconds*20
    assert game["cadence_stats"]["replies"] == len(ticks) and not any(
        game["cadence_stats"][k]
        for k in ("refused", "dropped", "replaced", "reloads", "relaunches")
    )
    assert not any(practice[k] for k in ("agent_errors", "dropped", "refused"))
    assert not game["action_errors"]
    grid = practice["decision_grid"]
    if verified_frames is None:
        assert not grid["gaps"]
    else:
        assert grid["observed_points"] == len(ticks)
        assert grid["unobserved_points"] == len(expected_turns)-len(ticks)
    return frames, turns, practice


def pads(image):
    """Locate the four largest distinct interior colors in the original full-resolution opening."""
    pixels = list(
        image.get_flattened_data()
        if hasattr(image, "get_flattened_data")
        else image.getdata()
    )
    colors = sorted(image.getcolors(image.width * image.height), reverse=True)
    points = []
    for count, color in colors:
        if count < image.width * image.height * 0.009:
            break
        if max(color) - min(color) < 40:
            continue
        hits = [i for i, value in enumerate(pixels) if value == color]
        x = int(median(i % image.width for i in hits))
        y = int(median(i // image.width for i in hits))
        if any(abs(x - u) < 30 and abs(y - v) < 30 for u, v in points):
            continue
        points.append((x, y))
    assert len(points) == 4, points
    by_height = sorted(points, key=lambda point: point[1])
    return sorted(by_height[:2]) + sorted(by_height[2:])


def header(image, box):
    x = image.width // 2
    left, top, right, bottom = box
    return image.crop((x + left, top, x + right, bottom))


def patch(image, point):
    x, y = point
    return ImageStat.Stat(image.crop((x - 3, y - 3, x + 4, y + 4))).median


def difference(left, right):
    return max(abs(a - b) for a, b in zip(left, right))


def score(folder, labels, role):
    frames, turns, practice = read_game(folder)
    assert practice["notebook_sha256"] == read(HERE / "builds.json")[role]["notebook"]
    pictures = folder / "pictures"
    with Image.open(pictures / (frames[0][1] + ".jpg")) as opening:
        points = pads(opening)
        idle = [patch(opening, p) for p in points]
    states = {}
    for _, key in frames:
        if key in states:
            continue
        path = pictures / (key + ".jpg")
        assert sha256(path.read_bytes()).hexdigest() == key
        with Image.open(path) as image:
            title = sha256(header(image, labels["box"]).tobytes()).hexdigest()
            level = labels["headings"][title]
            changed = [
                name
                for name, center, original in zip(PADS, points, idle)
                if difference(patch(image, center), original) > 45
            ]
        states[key] = (level, changed)
    levels = [(f, *states[k]) for f, k in frames]
    receipts = []
    for turn, following in pairwise(turns):
        ack = following["previous"]
        assert ack["tool"] == turn["tool"] and ack["ok"] is True
        assert not any(ack.get(k) for k in ("error", "dropped", "replaced", "notice"))
        if turn["tool"] != "click":
            continue
        assert turn["frame"] < ack["run_frame"] <= following["frame"]
        dest = turn["params"]
        with Image.open(pictures / (frames[0][1] + ".jpg")) as opening:
            inside = [
                name
                for name, center, original in zip(PADS, points, idle)
                if abs(dest["x"] - center[0]) <= opening.width * 0.10
                and abs(dest["y"] - center[1]) <= opening.height * 0.10
                and difference(patch(opening, (dest["x"], dest["y"])), original) < 12
            ]
        (pad,) = inside
        receipts.append(
            {
                "level": levels[turn["frame"] - 1][1],
                "pad": pad,
                "requested": turn["frame"],
                "applied": ack["run_frame"],
                "point": dest,
            }
        )
    pending = turns[-1]["params"] if turns[-1]["tool"] == "click" else None
    sequence, rounds, headings = [], [], []
    for level, items in groupby(levels, key=lambda v: v[1]):
        segment = list(items)
        assert len(segment) >= 2
        headings.append(
            {"level": level, "first": segment[0][0], "last": segment[-1][0]}
        )
    assert [h["level"] for h in headings] == list(range(len(headings))), headings
    for idx, h in enumerate(headings[1:], 1):
        clicks = [c for c in receipts if c["level"] == idx]
        stop = clicks[0]["requested"] if clicks else h["last"]
        interval = levels[h["first"] - 1 : stop]
        flashes = []
        for changed, chunk in groupby(interval, key=lambda v: v[2]):
            count = list(chunk)
            if changed:
                assert len(changed) == 1 and len(count) >= 2
                flashes.append(
                    {"pad": changed[0], "first": count[0][0], "last": count[-1][0]}
                )
        assert len(flashes) <= 1
        if flashes:
            sequence.append(flashes[0]["pad"])
        played = [c["pad"] for c in clicks]
        if played:
            assert flashes and flashes[0]["last"] < clicks[0]["requested"]
        complete = idx < len(headings) - 1
        matches = played == sequence[: len(played)] and len(played) <= len(sequence)
        if complete:
            assert matches and len(sequence) == len(played) == idx
        rounds.append(
            {
                "level": idx,
                "new_cue": flashes,
                "recalled": sequence.copy(),
                "clicks": clicks,
                "matched": matches,
                "advanced": complete,
            }
        )
    return {
        "opening": frames[0][1],
        "seed": practice["seed"],
        "frames": len(frames),
        "decisions": len(turns),
        "seconds": practice["game_s"],
        "notebook": practice["notebook_sha256"],
        "pads": {name: list(point) for name, point in zip(PADS, points)},
        "headings": headings,
        "completed": sum(row["advanced"] for row in rounds),
        "accepted_clicks": len(receipts),
        "final_click_without_receipt": pending,
        "rounds": rounds,
    }
