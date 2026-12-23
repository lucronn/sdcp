"""Find exact matches of the pictured road below the scoreboard between the two native drivers."""

import argparse
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
from itertools import groupby
from pathlib import Path
import sys
from PIL import Image, ImageChops

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "return-reserve"))
from assess import parsed, read, save, timeline
from t_assess import keys_at

# Off Line's 512 by 512 playfield starts at (64,64) in the 640 by 640 camera.
# Exclude the upper 64 camera rows of the playfield, which contain its scoreboard.
ROAD = (64, 128, 576, 576)


@lru_cache(maxsize=16)
def rgb(folder, image):
    data = (folder / "pictures" / (image + ".jpg")).read_bytes()
    assert sha256(data).hexdigest() == image
    with Image.open(BytesIO(data)) as frame:
        assert frame.size == (640, 640)
        return frame.convert("RGB")


def road_digest(folder, image):
    return sha256(rgb(folder, image).crop(ROAD).tobytes()).hexdigest()


def compare(folders, ids, measured):
    for folder, pinned in zip(folders, ids, strict=True):
        assert read(folder / "practice.json")["notebook_sha256"] == pinned
    cameras = [timeline(parsed(folder, "packets.jsonl")) for folder in folders]
    turns = [
        {
            row["frame"]: [row["tool"], row["params"]]
            for row in parsed(folder, "turns.jsonl")
        }
        for folder in folders
    ]
    assert all(set(c) == set(range(1, 2397)) for c in cameras) and all(
        len(t) == 599 for t in turns
    )
    a, b = cameras
    start = measured["vs_stripe"]["first_different_request"]
    stop = min(
        [2396]
        + [
            row["first_crash"]
            for k, row in measured["scores"].items()
            if k in ("stripe", "sustained") and row["first_crash"] is not None
        ]
    )
    if start is None:
        assert a == b and turns[0] == turns[1]
        return dict(
            first_changed_reply=None,
            through=stop,
            whole_run_identical=True,
            shared_intervals=[],
        )
    road_equal = []
    outside_differences = {}
    for tick in range(start, stop + 1):
        if a[tick] != b[tick]:
            delta = ImageChops.difference(
                rgb(folders[0], a[tick]), rgb(folders[1], b[tick])
            )
            if delta.crop(ROAD).getbbox() is not None:
                continue
            box = delta.getbbox()
            if box is not None:
                outside_differences[tick] = box
        road_equal.append(tick)
    spans = []
    for _, g in groupby(enumerate(road_equal), lambda item: item[1] - item[0]):
        span = [tick for _, tick in g]
        first, last = span[0], span[-1]
        controls = [f for f in sorted(turns[0]) if first <= f <= last]
        differing = [f for f in controls if turns[0][f] != turns[1][f]]
        first_change = differing[0] if differing else None
        sample = None
        if first_change is not None:
            f = first_change
            sample = dict(
                frame=f,
                pictures=[a[f], b[f]],
                road_sha256=road_digest(folders[0], a[f]),
                choices=[r[f] for r in turns],
                applied_keys=[keys_at(folder, f) for folder in folders],
            )
            assert sample["road_sha256"] == road_digest(folders[1], b[f])
            assert all(keys is not None for keys in sample["applied_keys"])
        changed = [outside_differences[f] for f in span if f in outside_differences]
        bounds = None
        if changed:
            left, top, right, bottom = zip(*changed)
            bounds = [min(left), min(top), max(right), max(bottom)]
        spans.append(
            dict(
                first=first,
                last=last,
                frames=len(span),
                matching_full_pictures=len(span) - len(changed),
                matching_encoded_pictures=sum(a[f] == b[f] for f in span),
                differences_outside_road_xyxy=bounds,
                matching_initial_replies=sum(f < first_change for f in controls)
                if differing
                else len(controls),
                differing_reply_frames=differing,
                first_changed_choice=sample,
            )
        )
    return dict(
        first_changed_reply=start,
        through=stop,
        whole_run_identical=False,
        shared_intervals=spans,
    )


def measure(current, prior):
    rows = read(HERE / "outcome.json")["known"]
    previous = HERE.parent / "preserve-stripe-ticks"
    ids = [read(s / "builds.json")["trial"]["notebook"] for s in (previous, HERE)]
    repeats = read(HERE / "repeats.json") if (HERE / "repeats.json").is_file() else {}
    p_repeat = (
        read(previous / "repeats.json") if (previous / "repeats.json").is_file() else {}
    )
    data = {}
    for name, row in rows.items():
        pair = [
            p
            / ("primary-repeat" if name in retry.get("primary", []) else "primary")
            / name
            / (name + "-trial")
            for p, retry in [(prior, p_repeat), (current, repeats)]
        ]
        data[name] = compare(pair, ids, row)
    return dict(camera=[640, 640], bounds_xyxy=list(ROAD), fps=20, roads=data)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("current", type=Path)
    p.add_argument("prior", type=Path)
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    data = measure(args.current.resolve(), args.prior.resolve())
    if args.check:
        assert data == read(HERE / "playfield-rejoin.json")
    else:
        save(HERE / "playfield-rejoin.json", data)
    for name, road in data["roads"].items():
        print(
            name,
            [
                (
                    s["first"],
                    s["last"],
                    s["matching_full_pictures"],
                    s["matching_initial_replies"],
                )
                for s in road["shared_intervals"]
            ],
        )
