"""Find the score checkpoints and terminal captions in the original 20 Hz pictures."""

import argparse
import gzip
import json
import sys
from collections import OrderedDict
from hashlib import sha256
from io import BytesIO
from itertools import pairwise
from pathlib import Path

import numpy as np
from banner import MESSAGE_BOX, label, models
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from check import confirmed, slide
from score import panel_readings, templates


def frame_index(packets):
    index = {}
    for packet in packets:
        for time, key in [*packet["recent"], (packet["seconds"], packet["image"])]:
            frame = round(time * 20)
            assert abs(frame / 20 - time) < 0.00001
            assert index.setdefault(frame, key) == key
    return dict(sorted(index.items()))


def first_fading_picture(hit, crop):
    """Find the first change from stationary tiles toward the verified end caption."""
    start, final = hit - 10, hit + 25
    frames = {f: crop(f) for f in (*range(start, hit + 1), final)}
    if any(v is None for v in frames.values()):
        return None
    background = frames[start]
    different = next(
        (
            f
            for f in range(start + 1, hit + 1)
            if not np.array_equal(frames[f], background)
        ),
        None,
    )
    if different is None or different - start < 3:
        return None
    target = frames[final].astype(np.int32)

    def distance(f):
        delta = frames[f] - target
        return int(np.sum(delta * delta, dtype=np.int64))

    errors = [distance(f) for f in range(different - 1, hit + 1)]
    if errors[1] >= errors[0] or any(b > a for a, b in pairwise(errors)):
        return None
    return different


def corroborated_merge(rows, frame, best, agreed):
    prior = next(
        (f for f in sorted(rows, reverse=True) if f < frame and rows[f]["key"]), None
    )
    if prior is None or prior + 4 > frame or rows[prior]["board"] is None:
        return None
    for f in range(prior + 4, frame + 1, 4):
        if f not in rows or not confirmed(rows[f]["previous"], rows[f - 4]["tool"], f):
            return None
    before = agreed(prior)
    if before is None or agreed(prior + 4) != before:
        return None
    moved, gain = slide(rows[prior]["board"], rows[prior]["key"])
    if moved != rows[prior]["board"] and gain > 0 and before + gain == best:
        return prior
    return None


def inspect(run, evidence, boards=None):
    packets = json.loads((run / "pictures.json").read_bytes())
    index = frame_index(packets)
    decisions = {p["frame"] for p in packets}
    reader, letters = templates(), models()
    readings, strips = {}, OrderedDict()
    for key in dict.fromkeys(index.values()):
        raw = (run / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(raw).hexdigest() == key
        with Image.open(BytesIO(raw)) as image:
            assert image.size == (840, 850)
            panel = image.crop((0, 86, 840, 145))
            pixels = panel.tobytes()
            if pixels not in strips:
                strips[pixels] = panel_readings(panel, reader)
                if len(strips) > 64:
                    strips.popitem(last=False)
            else:
                strips.move_to_end(pixels)
            readings[key] = (strips[pixels], label(image, letters))

    def agreed(f):
        values = readings[index[f]][0]
        if len(values) == 2 and values[0] is not None and values[0] == values[1]:
            return values[0]
        return None

    def picture(f):
        return {"frame": f, "seconds": f / 20, "image": index[f]}

    evidence.mkdir(exist_ok=True)

    def retain(f):
        data = (run / "pictures" / (index[f] + ".jpg")).read_bytes()
        (evidence / f"{f}.jpg").write_bytes(data)
        return picture(f)

    def crop(f):
        if f not in index:
            return None
        with Image.open(run / "pictures" / (index[f] + ".jpg")) as im:
            return np.asarray(im.crop(MESSAGE_BOX).convert("L"))

    def checkpoint(f):
        panels = readings[index[f]][0]
        score = agreed(f)
        support = []
        method = "SCORE and BEST" if score is not None else "unresolved"
        if score is None and len(panels) == 2 and panels[1] is not None:
            # The game starts at zero and receives only arrows. Corroborate the
            # pictured BEST with a directly agreeing pair on either side.
            near = [
                tick
                for tick in range(f - 16, f + 17)
                if tick in index and agreed(tick) == panels[1]
            ]
            before = [tick for tick in near if tick < f]
            after = [tick for tick in near if tick > f]
            if before and after:
                score = panels[1]
                method = "BEST between equal printed SCORE and BEST readings"
                support = [retain(before[-1]), retain(after[0])]
            elif f in decisions:
                with gzip.open(
                    boards or evidence.parent / "boards.jsonl.gz", "rt"
                ) as stream:
                    rows = {r["frame"]: r for r in map(json.loads, stream)}
                prior = corroborated_merge(rows, f, panels[1], agreed)
                if prior is not None:
                    score = panels[1]
                    method = "BEST and the last acknowledged scoring slide"
                    support = [retain(prior), retain(prior + 4)]
        when = (
            next(
                (
                    tick
                    for tick in sorted(decisions)
                    if tick <= f and agreed(tick) == score
                ),
                None,
            )
            if score is not None
            else None
        )
        return {
            **retain(f),
            "panels": panels,
            "score": score,
            "method": method,
            "support": support,
            "first_equal_score": retain(when) if when is not None else None,
        }

    spans = []
    for f, key in index.items():
        kind = readings[key][1]
        if kind:
            if spans and spans[-1]["kind"] == kind and spans[-1]["last"] == f - 1:
                spans[-1]["last"] = f
            else:
                spans.append({"kind": kind, "first": f, "last": f})
    first_messages = {}
    for kind in ("win", "loss"):
        hit = next(
            (
                span["first"]
                for span in spans
                if span["kind"] == kind and span["last"] > span["first"]
            ),
            None,
        )
        if hit is not None:
            fade = first_fading_picture(hit, crop)
            first_messages[kind] = {
                **picture(hit),
                "first_fade": retain(fade) if fade is not None else None,
                "surrounding_pictures": [
                    retain(f)
                    for f in (*range(hit - 10, hit + 5), hit + 25)
                    if f in index
                ],
            }
    crossings = {}
    decreases = []
    previous = 0
    for f in sorted(decisions):
        score = agreed(f)
        if score is None:
            continue
        if score < previous:
            decreases.append([f, previous, score])
        previous = score
        for value in (4000, 8000, 16000):
            if score >= value and str(value) not in crossings:
                crossings[str(value)] = {**retain(f), "score": score}
    six = max(f for f in index if f <= 7196)
    return {
        "distinct_jpegs": len(readings),
        "first_frame": min(index),
        "last_frame": max(index),
        "observed_camera_frames": len(index),
        "absent_camera_frames": sorted(set(range(1, max(index) + 1)) - index.keys()),
        "first_messages": first_messages,
        "message_spans": spans,
        "six_minutes": checkpoint(six),
        "finish": checkpoint(max(index)),
        "score_thresholds": crossings,
        "decreasing_decision_reads": decreases,
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("run", type=Path)
    p.add_argument("evidence", type=Path)
    p.add_argument(
        "--boards", type=Path, help="Verified decision journal for covered score boxes"
    )
    print(json.dumps(inspect(**vars(p.parse_args())), indent=2))
