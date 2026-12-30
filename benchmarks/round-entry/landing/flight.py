"""Measure visible motion, platform contact and restarts on an ordinary ten-minute camera."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
from itertools import groupby
import json
from pathlib import Path
from runpy import run_path
from statistics import median
import sys
from tempfile import TemporaryDirectory
from typing import NamedTuple

import numpy as np
from PIL import Image


PRIOR = "1be6be3f005bf0485167271ed2fc002f47d0061f400fdc51665fd46de7766210"
READER = "05c4caa3bdf890d52564d66c88b1adb2e8eac4270fb3c513acb19974a921c5c3"


class View(NamedTuple):
    x: float
    y: float
    touching: bool
    ledges: list
    over: bool


def spans(mask):
    starts = np.flatnonzero(mask & ~np.r_[False, mask[:-1]])
    ends = np.flatnonzero(mask & ~np.r_[mask[1:], False]) + 1
    return zip(starts.tolist(), ends.tolist(), strict=True)


def locate(data):
    with Image.open(BytesIO(data)) as image:
        image.draft("RGB", (320, 200))
        assert image.size == (320, 200)
        pixels = np.asarray(image.convert("RGB"), dtype=np.int16)
    red, green, blue = pixels.transpose(2, 0, 1)
    # The centered grey end lettering stays visible throughout a stopped board.
    center = pixels[88:112, 90:230]
    over = np.count_nonzero((np.ptp(center, axis=2) < 30) & (abs(center[:, :, 1] - 97) < 28)) > 200
    field = (blue - red > 59) & (blue - green > 38)
    ledges = [(left, top, right, bottom) for top, bottom in spans(field.sum(axis=1) >= 2)
              for left, right in spans(field[top:bottom].any(axis=0)) if right - left >= 3]
    ys, xs = np.where((green - red > 49) & (green - blue > 37))
    if not len(xs):
        return View(float("nan"), float("nan"), False, ledges, over)
    x, y, r, b = int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1
    touching = any(l < r and right > x and abs(top - b) <= 2 for l, top, right, _ in ledges)
    return View((x + r) / 2, (y + b) / 2, touching, ledges, over)


def camera(folder, card):
    @lru_cache(maxsize=8)
    def frame(key):
        data = (folder / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(data).hexdigest() == key
        return locate(data)

    def ledger(name):
        data = (folder / name).read_bytes()
        assert sha256(data).hexdigest() == card["evidence"][name]
        return data

    pictures = json.loads(ledger("pictures.json"))
    turns = map(json.loads, ledger("turns.jsonl").splitlines())
    views, keys, taps = [None], [None], []
    previous = None
    for turn, picture in zip(turns, pictures, strict=True):
        tick = turn["frame"]
        assert tick == picture["frame"] == len(views) + 3
        if previous:
            receipt = turn["previous"]
            assert receipt["ok"] and receipt["frame"] == tick and receipt["tool"] == previous
        assert picture["held"]["keys"] == (["Space"] if previous == "press_key" else [])
        if turn["tool"] == "press_key":
            assert turn["params"] == {"key": "Space", "hold_ms": 100}
            taps.append(tick)
        else:
            assert turn["tool"] == "skip" and not turn["params"]
        previous = turn["tool"]
        for seconds, key in picture["recent"]:
            assert round(seconds * 20) == len(views)
            views.append(frame(key))
            keys.append(key)
        assert keys[-1] == picture["image"] == turn["image_sha256"]
    assert len(pictures) == card["steps"] == 2999 and len(views) - 1 == card["pictures"] == 11996
    return views, keys, taps


def rise(views, q, k):
    """Subtract the vertical drift of unambiguously paired ledges from the avatar's rise."""
    before, after = views[q], views[q + k]
    offsets = []
    for left, top, right, _ in before.ledges:
        if not 6 < top < 180:
            continue
        shifts = [t - top for l, t, r, _ in after.ledges
                  if abs(l - left) < 3 and abs(r - right) < 3 and t > 6 and -1 <= t - top <= 8 * k]
        if len(shifts) == 1:
            offsets.append(shifts[0])
    if offsets:
        return before.y - after.y + median(offsets)
    return float("nan")


def distribution(values):
    clean = [v for v in values if np.isfinite(v)]
    if not clean:
        return dict(count=0)
    low, middle, high = np.percentile(clean, [25, 50, 75]).round(3).tolist()
    return dict(count=len(clean), p25=low, median=middle, p75=high)


def analyze(views, taps):
    x = np.array([float("nan")] + [p.x for p in views[1:]])
    still = np.abs(np.diff(x)) <= .75
    # An edge touch counts as support only with a stationary horizontal neighbor.
    support = np.array([False] + [p.touching for p in views[1:]]) & (np.r_[False, still] | np.r_[still, False])
    ends = list(spans(np.array([False] + [p.over for p in views[1:]])))
    starts = [taps[0] + 6] + [end for _, end in ends if end < len(views)]
    finishes = [begin for begin, _ in ends]
    if len(starts) > len(finishes):
        finishes.append(len(views))
    repeats = defaultdict(list)
    speeds, reset_lifts, lives = [], [], []
    lifts, travel = defaultdict(list), defaultdict(list)
    directions = Counter()
    for life, (start, end) in enumerate(zip(starts, finishes, strict=True), 1):
        assert start - 6 in taps and start < end and np.isfinite(x[start]), (life, start)
        presses = [t for t in taps if start <= t < end]
        contacts = []
        depth = 0
        for number, tap in enumerate(presses, 1):
            # Delivery is four frames later. The last pre-steering picture follows it by one.
            q = tap + 5
            limit = min(end, presses[number] + 5 if number < len(presses) else end)
            if q + 3 >= end:
                continue
            depth = 1 if support[q] else depth + 1
            if all(76 <= value <= 244 for value in x[q - 3:q + 4]):
                before, after = x[q] - x[q - 3], x[q + 3] - x[q]
                if abs(after) > 2:
                    directions["moving"] += 1
                    directions["alternating"] += int((after < 0) == bool(number % 2))
                    if abs(before) > 2:
                        directions["moving_before_and_after"] += 1
                        directions["reversed"] += int(before * after < 0)
            if q + 8 <= limit and q + 8 < end and not support[q + 1:q + 9].any():
                speeds.append(abs(x[q + 8] - x[q]) / 8)
            if depth <= 8 and not support[q + 1:q + 4].any():
                speed = rise(views, q, 3) / 3
                lifts[depth].append(speed)
                if number > 1 and support[q]:
                    reset_lifts.append(speed)
                if q + 12 < limit and not support[q + 1:q + 13].any():
                    travel[depth].append(rise(views, q, 12))
            # Count only the first fresh attachment after a tap. Missing pixels cannot prove a landing.
            for t in range(q + 1, limit):
                if support[t] and not support[t - 1] and np.isfinite(x[t - 1]):
                    contacts.append(t)
                    break
        completed = end < len(views)
        if completed:
            repeats[end - start, tuple(p - start for p in presses)].append(life)
        lives.append(dict(life=life, start=start, game_over=end if completed else None,
                          seconds=(end - start) / 20, taps=len(presses), contacts=contacts,
                          bottom=completed and views[end].y >= 180,
                          since_landing_s=(end - (contacts[-1] if contacts else start)) / 20))
    finished = [life for life in lives if life["game_over"]]
    contacts = [t for life in lives for t in life["contacts"]]
    streak = max((sum(1 for _ in g) for value, g in groupby(support) if value), default=0)
    return dict(taps=len(taps), longest_tap_gap_s=max(np.diff(taps), default=0) / 20,
                game_overs=len(ends), restarts=len(starts) - 1, bottom_exits=sum(l["bottom"] for l in finished),
                game_over_s=sum(b - a for a, b in ends) / 20, lives=len(lives), contacts=len(contacts),
                snap_up_19px=sum(views[t - 1].y - views[t].y >= 19 for t in contacts),
                longest_supported_s=streak / 20, longest_active_s=max(l["seconds"] for l in lives),
                completed_s=distribution(l["seconds"] for l in finished),
                terminal_unattached_s=distribution(l["since_landing_s"] for l in finished),
                repeated_schedules=[v for v in repeats.values() if len(v) > 1],
                direction=dict(directions), horizontal_px_per_frame=distribution(speeds),
                after_support_px_per_frame=distribution(reset_lifts),
                lift=[dict(tap=n, up_px_per_frame=distribution(lifts[n]), rise_12_frames=distribution(travel[n]))
                      for n in sorted(lifts)], rounds=lives)


def run(args):
    folder = args.episodes / ("jujump" if args.prior else "0")
    report = (folder / "candidate.json").read_bytes()
    pin = sha256(report).hexdigest()
    if args.prior:
        assert pin == PRIOR
    data = json.loads(report)
    card, replay = data["recorded"], data["replay"]
    assert data["role"] == "candidate" and data["seconds"] == 600 and not data.get("delay_ms", 0)
    assert data["notebook"] == card["notebook"] == replay["notebook"]
    assert replay["matching"] == card["steps"] and replay["ordered_requests"] == card["ordered_requests"]
    source = args.benchmarks / "round-entry/one-key/evidence.py"
    assert sha256(source.read_bytes()).hexdigest() == READER
    reader = run_path(str(source))["Recordings"](args.benchmarks)
    archive = folder / "candidate.tar.xz"
    assert sha256(archive.read_bytes()).hexdigest() == data["archive"]["sha256"]
    with TemporaryDirectory() as tmp:
        root = Path(tmp) / "camera"
        assert reader.restore(archive, ["candidate"], root) == data["archive"]["pictures"]
        views, keys, taps = camera(root / "candidate", card)
    scores = {}
    first = next((r for r in card["scores"]["600"]["records"] if r["points"] > 0), None)
    for key, row in (("first_positive", first), ("60", card["scores"]["60"]), ("600", card["scores"]["600"])):
        if row is None:
            scores[key] = None
            continue
        f = row["frame"]
        assert 2 <= f <= (1196 if key == "60" else 11996)
        proof = keys[f - 1:f + 1]
        if "jpegs" in row:
            assert row["jpegs"] == proof
        scores[key] = dict(points=row["points"], frame=f, seconds=f / 20, jpegs=proof)
    return dict(notebook=card["notebook"], capture=pin, archive=data["archive"]["sha256"],
                fps=20, size=[320, 200], scores=scores, **analyze(views, taps))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("benchmarks", type=Path)
    cli.add_argument("episodes", type=Path)
    cli.add_argument("--prior", action="store_true")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    args = cli.parse_args()
    args.benchmarks = args.benchmarks.resolve()
    args.episodes = args.episodes.resolve()
    print(json.dumps(run(args), indent=2, allow_nan=False))
