"""Check the first interrupted HUD reading against the original site pictures."""

import argparse
from collections import Counter
from hashlib import sha256
from itertools import groupby
import json
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
common = run_path(str(HERE / "verify.py"))
from public_observer import read_scene


def gaps(record):
    policy = {s["frame"]: s for s in record["policy"]}
    result = []
    for scene, sequence in groupby(record["turns"], key=lambda t: t["cave_scene"]):
        rows = list(sequence)
        if scene != "unknown":
            continue
        assert all(row["tool"] == "skip" for row in rows)
        first, last = rows[0], rows[-1]
        pending = policy[first["frame"]]["before"] or {}
        result.append(
            dict(
                start=first["frame"],
                end=last["frame"],
                observations=len(rows),
                action=pending.get("action"),
                site=pending.get("point"),
            )
        )
    return result


def verify(assets):
    long, first_capture, short = [
        common["read"](HERE / "games" / (name + ".json.gz"))
        for name in ("mac-trial", "mac-capture", "mac-capture-repeat")
    ]
    for record in (first_capture, short):
        assert record["ready"] == long["ready"] and record["source"] == long["source"]
    first_end = first_capture["turns"][-1]["seconds"]
    first_comparison = common["comparison"](long, first_capture, max_seconds=first_end)
    end = short["turns"][-1]["seconds"]
    matched = common["comparison"](long, short, max_seconds=end)
    assert (
        matched["first_difference"] is None
        and not matched["only_control"]
        and not matched["only_trial"]
    )
    all_gaps = gaps(long)
    first = gaps(short)[0]
    assert first == all_gaps[0]
    by_frame = {t["frame"]: t for t in short["turns"]}
    policy = {s["frame"]: s for s in short["policy"]}
    grid = by_frame[first["start"]]["grid_frames"]
    frames = [first["start"] - grid, first["start"], first["end"], first["end"] + grid]
    views = []
    for frame in frames:
        row = by_frame[frame]
        key = row["image_sha256"]
        assert policy[frame]["picture"] == key
        path = HERE / "pictures" / (key + ".jpg")
        if assets is not None and not path.exists():
            raw = (assets / path.name).read_bytes()
            assert sha256(raw).hexdigest() == key
            path.write_bytes(raw)
        raw = path.read_bytes()
        assert sha256(raw).hexdigest() == key
        scene, _, hud = read_scene(raw)
        assert scene == row["cave_scene"]
        counts = [
            hud.crop((x, 0, x + 62, hud.height)).histogram()[255]
            for x in (14, 337, 656)
        ]
        assert (min(counts) >= 90) == (scene == "battle")
        views.append(
            dict(
                seconds=row["seconds"],
                scene=scene,
                pixels_in_labels=counts,
                image=key,
                held_pointer=policy[frame]["held"]["pointer"],
                next_action=row["tool"],
            )
        )
    count = Counter(
        (tuple(x["site"]) if x["site"] is not None else None) for x in all_gaps
    )
    return dict(
        first_capture=dict(
            delivered=len(first_capture["turns"]),
            missed=first_capture["practice"]["decision_grid"]["unobserved_points"],
            comparison=first_comparison,
            interruptions=gaps(first_capture),
        ),
        capture_seconds=end,
        compared_turns=matched["shared_turns"],
        first_interruption=first,
        samples=views,
        total_unknown=sum(x["observations"] for x in all_gaps),
        interruptions=len(all_gaps),
        locations=[dict(site=k, count=v) for k, v in count.most_common()],
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path)
    print(json.dumps(verify(parser.parse_args().assets), indent=2))
