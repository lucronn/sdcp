"""Measure pictured board geometry and follow acknowledged clicks in the official camera."""

from argparse import ArgumentParser
from bisect import bisect_left, bisect_right
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from statistics import median
import tarfile

import numpy as np
from PIL import Image


def rgb(jpeg):
    with Image.open(BytesIO(jpeg)) as picture:
        return np.asarray(picture.convert("RGB"), dtype=np.int16)


def opening_bounds(pixels):
    # The exterior checker follows the connected dark L on each covered square.
    # The sampled shade comes from the archived 900-pixel camera, independent
    # of the entrant's gray transition detector.
    dark = np.max(np.abs(pixels - (187, 182, 165)), axis=2) < 14
    padded = np.pad(dark, 1)
    stride = padded.shape[1]
    mask = padded.ravel()
    boxes = []
    for seed in np.flatnonzero(mask).tolist():
        if not mask[seed]:
            continue
        top = bottom = seed // stride
        left = right = seed % stride
        stack = [seed]
        mask[seed] = False
        while stack:
            point = stack.pop()
            y, x = divmod(point, stride)
            left, right = min(left, x), max(right, x)
            top, bottom = min(top, y), max(bottom, y)
            for neighbor in (point - 1, point + 1, point - stride, point + stride):
                if mask[neighbor]:
                    mask[neighbor] = False
                    stack.append(neighbor)
        width, height = right - left + 1, bottom - top + 1
        if 19 <= min(width, height) <= max(width, height) <= 1.12 * min(width, height):
            boxes.append((left - 1, top - 1, right, bottom))
    # The referee was registered for this upstream game's ten-by-ten board.
    # Require ten independent Ls in every row and column before using its coordinates.
    if len(boxes) != 100:
        raise ValueError(f"Expected 100 distinct square bevels, saw {len(boxes)}")
    boxes.sort(key=lambda b: b[3])
    rows = [sorted(boxes[i : i + 10], key=lambda b: b[2]) for i in range(0, 100, 10)]
    for row in rows:
        assert max(b[3] for b in row) - min(b[3] for b in row) <= 2
    for column in zip(*rows, strict=True):
        assert max(b[2] for b in column) - min(b[2] for b in column) <= 2
    xs = [round(median(row[0][0] for row in rows)) - 1]
    xs.extend(round(median(b[2] for b in column)) for column in zip(*rows, strict=True))
    ys = [round(median(b[1] for b in rows[0])) - 1]
    ys.extend(round(median(b[3] for b in row)) for row in rows)
    for axis in (xs, ys):
        steps = np.diff(axis)
        assert min(steps) > 18 and max(steps) - min(steps) <= 3
    return xs, ys


def tiles(pixels, xs, ys):
    board = []
    for y, bottom in zip(ys, ys[1:]):
        for x, right in zip(xs, xs[1:]):
            cell = pixels[y:bottom, x:right]
            h, w = cell.shape[:2]
            vertical = cell[h // 3 : 2 * h // 3]
            horizontal = cell[:, w // 3 : 2 * w // 3]
            left_edge = np.median(vertical[:, :4, 0], axis=0)
            right_edge = np.median(vertical[:, -4:, 0], axis=0)
            center = cell[h // 5 : -h // 5, w // 5 : -w // 5]
            if max(left_edge) > 233 and min(right_edge) < 204:
                colored = (center[:, :, 0] - center[:, :, 1] > 60) & (
                    center[:, :, 1] < 155
                )
                board.append("flag" if np.count_nonzero(colored) >= 8 else "covered")
            elif (
                min(left_edge) < 178
                and min(np.median(horizontal[:4, :, 0], axis=1)) < 178
            ):
                board.append("open")
            else:
                board.append("unknown")
    return tuple(board)


def read(folder):
    receipt = json.loads((folder / "gateway.json").read_bytes())
    archive = folder / "game.tar.gz"
    assert sha256(archive.read_bytes()).hexdigest() == receipt["archive_sha256"]
    with tarfile.open(archive) as tar:

        def raw(name):
            return tar.extractfile(name).read()

        packets = json.loads(raw("pictures.json"))
        turns = [json.loads(line) for line in raw("turns.jsonl").splitlines()]
        (game,) = json.loads(raw("gga_run_details.json"))["per_game_results"]
        clock = {
            round(t * 20): key for packet in packets for t, key in packet["recent"]
        }
        assert all(
            p["image"] == t["image_sha256"] and p["frame"] == t["frame"]
            for p, t in zip(packets, turns, strict=True)
        )
        assert game["seed"] == receipt["seed"]
        first = packets[0]["image"]

        def jpeg(key):
            data = raw("pictures/" + key + ".jpg")
            assert sha256(data).hexdigest() == key
            return data

        opening = rgb(jpeg(first))
        assert (folder / "opening.jpg").read_bytes() == jpeg(first)
        assert (folder / "finish.jpg").read_bytes() == jpeg(packets[-1]["image"])
        xs, ys = opening_bounds(opening)

        @lru_cache(maxsize=None)
        def state(key):
            return tiles(rgb(jpeg(key)), xs, ys)

        assert state(first) == ("covered",) * 100
        timeline = sorted(clock)
        # Classify every unique original camera and retain any ambiguous tile.
        states = {key: state(key) for key in set(clock.values())}
        clicks = [(i, t) for i, t in enumerate(turns) if t["tool"] == "click"]
        answered = []
        for index, (i, t) in enumerate(clicks):
            x, y = t["params"]["x"], t["params"]["y"]
            col, row = bisect_right(xs, x) - 1, bisect_right(ys, y) - 1
            item = dict(frame=t["frame"], x=x, y=y)
            reply = turns[i + 1]["previous"] if i + 1 < len(turns) else {}
            item["acknowledged"] = (
                reply.get("tool") == "click" and reply.get("ok") is True
            )
            if 0 <= col < 10 and 0 <= row < 10:
                square = row * 10 + col
                item.update(square=square, before=state(t["image_sha256"])[square])
                last = (
                    clicks[index + 1][1]["frame"]
                    if index + 1 < len(clicks)
                    else timeline[-1]
                )
                first_frame = max(
                    t["frame"] + 1, reply.get("run_frame") or t["frame"] + 1
                )
                for f in timeline[
                    bisect_left(timeline, first_frame) : bisect_right(timeline, last)
                ]:
                    seen = states[clock[f]][square]
                    if seen not in (item["before"], "unknown"):
                        item.update(after=seen, changed_frame=f)
                        break
            answered.append(item)
        end = state(packets[-1]["image"])
        info = packets[0]["info"]
        assert not {"game_id", "title", "genre"}.intersection(info)
        report = dict(
            seed=game["seed"],
            viewport=[opening.shape[1], opening.shape[0]],
            bounds=[xs, ys],
            opening=first,
            final=packets[-1]["image"],
            decisions=len(turns),
            drawn=game["picture_stats"]["drawn"],
            seconds=game["elapsed_s"],
            errors=game["action_errors"],
            refused=game["cadence_stats"]["refused"],
            dropped=game["cadence_stats"]["dropped"],
            capped=game.get("wall_capped_s"),
            final_open=end.count("open"),
            final_flags=end.count("flag"),
            unknown_pictures=sum("unknown" in v for v in states.values()),
            final_unknown=end.count("unknown"),
            clicks=answered,
        )
        return report


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    args = cli.parse_args()
    print(json.dumps(read(args.folder), indent=2))
