"""Replay the movement measurements from the original SDCP crops and input receipts."""

import json
from hashlib import sha256
from pathlib import Path
from PIL import Image
from measure import position, reference

HERE = Path(__file__).resolve().parent


def record(name):
    return json.loads((HERE / (name + ".json")).read_bytes())


def original(r):
    with Image.open(HERE / r["file"]) as im:
        image = im.convert("RGBA")
    assert sha256(image.tobytes()).hexdigest() == r["sha256"]
    return image


def scene_change(name):
    r = record(name)
    before, after = r["before"], r["after"]
    assert before["surface"] == after["surface"] and before["bounds"] == after[
        "bounds"
    ] == [514, 357, 250, 170]
    assert (
        before["frame"] < after["frame"]
        and before["timestamp_ns"] < after["timestamp_ns"]
    )
    if "control" in r:
        assert (
            before["timestamp_ns"]
            < r["input_start_ns"]
            < r["input_end_ns"]
            <= after["timestamp_ns"]
        )
        assert (
            r["up"] > r["down"]
            and r["control"]["code"]
            == {"arena-left": "KeyA", "arena-right": "KeyD"}[name]
        )
    a, b = (original(x).tobytes() for x in (before, after))
    fraction = round(
        sum(
            max(abs(a[i + c] - b[i + c]) for c in range(3)) >= 18
            for i in range(0, len(a), 16)
        )
        / (len(a) // 16),
        4,
    )
    assert fraction == r["changed"]
    return fraction


def crate_edge(im):
    # A second measurement follows the vertical crate edge above the reference patch.
    grey = im.convert("L")
    return max(
        range(95, 222),
        key=lambda x: sum(
            abs(grey.getpixel((x + 2, y)) - grey.getpixel((x - 2, y)))
            for y in range(27, 68)
        ),
    )


def excursion(name):
    raw = record("settled-" + name)
    rows = raw["rows"]
    positions = []
    edges = []
    for n, r in enumerate(rows):
        with Image.open(HERE / r["file"]) as im:
            assert im.size == (250, 170)
            if n == 0:
                anchor = reference(im)
            x = position(im, anchor)
            edges.append(crate_edge(im))
        assert x == r["x"] and x is not None
        positions.append(x)
        if n:
            assert (
                r["frame"] > rows[n - 1]["frame"]
                and r["observed_ns"] > rows[n - 1]["observed_ns"]
            )
        if "key" in r:
            assert (
                rows[n - 1]["observed_ns"]
                < r["input_start_ns"]
                < r["input_end_ns"]
                <= r["observed_ns"]
            )
            assert r["up"] > r["down"]
    assert positions[0] == positions[1] and edges[0] == edges[1]
    assert abs(positions[2] - positions[1]) >= 8 and abs(edges[2] - edges[1]) >= 8
    assert abs(positions[-1] - positions[1]) <= 4 and abs(edges[-1] - edges[1]) <= 4
    return dict(
        positions=positions,
        crate_edges=edges,
        keys=[r["key"] for r in rows if "key" in r],
    )


def verify():
    stalled = {}
    for name in ("return-left", "bands-left", "texture-left"):
        r = record(name)
        assert len(r["rows"]) == 2 and all("key" not in row for row in r["rows"])
        stalled[name] = r["result"]
    viewer = record("spectator")["samples"]
    assert viewer[-1]["video_frames_received"] > viewer[0]["video_frames_received"]
    return dict(
        changed_fraction={
            n: scene_change("arena-" + n) for n in ("idle", "left", "right")
        },
        returns={n: excursion(n) for n in ("left", "right")},
        stopped_before_input=stalled,
        viewer=dict(
            first_frames=viewer[0]["video_frames_received"],
            last_frames=viewer[-1]["video_frames_received"],
            seconds=viewer[-1]["seconds"],
            distinct_samples=len({r["scene_sha256"] for r in viewer}),
        ),
    )


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
