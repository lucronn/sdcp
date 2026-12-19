"""Check the arena trial from its saved compositor crops and kernel receipts."""

import io
import json
import statistics
import tarfile
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent


def read(archive, name):
    return archive.extractfile("evidence/" + name).read()


def picture(archive, name, size):
    with Image.open(io.BytesIO(read(archive, name))) as image:
        assert image.size == size
        return image.convert("RGB")


def record(archive, name):
    return json.loads(read(archive, name + ".json"))


def check_clock(rows, clock):
    for a, b in zip(rows, rows[1:]):
        assert a["frame"] < b["frame"] and a[clock] < b[clock]


def wall_edge(im):
    pixels = im.load()

    def sky(x, y):
        r, g, b = pixels[x, y]
        return 150 < r < 191 and 53 < g < 90 and 39 < b < 70 and r - g > 75

    edges = [
        next(x for x in range(136, 226) if all(sky(x + i, y) for i in range(5)))
        for y in range(6, 30)
    ]
    assert max(edges) - min(edges) <= 2
    return int(statistics.median(edges))


def check_sideways(archive):
    walk = record(archive, "wall-right")
    assert walk["result"] == "outbound displacement unverified"
    rows = walk["rows"]
    check_clock(rows, "observed_ns")
    a, b, moved = rows
    assert moved["key"] == "KeyD" and moved["x"] is None
    assert moved["down"] < moved["up"]
    assert b["observed_ns"] < moved["input_start_ns"] < moved["input_end_ns"] < moved["observed_ns"]
    xs = [wall_edge(picture(archive, row["file"], (246, 160))) for row in rows]
    assert xs[:2] == [195, 195] and xs[2] == 184

    look = record(archive, "look")
    assert look["result"] == "finished" and look["release"]["emissions"] == 0
    frames = look["frames"]
    check_clock(frames, "ns")
    assert all(row["surface"] == "9" for row in frames)
    wall = [wall_edge(picture(archive, row["file"], (246, 160))) for row in frames]
    assert len(set(wall)) == 1
    for i, (cmd, dx) in enumerate(zip(look["inputs"], (24, -24), strict=True)):
        assert cmd["dx"] == dx and cmd["emissions"] == 3
        assert frames[i + 1]["ns"] < int(cmd["start_ns"]) <= int(cmd["end_ns"]) < frames[i + 2]["ns"]
        before, after = frames[i + 1]["cursor"], frames[i + 2]["cursor"]
        assert [after[0] - before[0], after[1] - before[1]] == [dx, 0]
    assert frames[-1]["ns"] < int(look["release"]["end_ns"])
    return {"strafe_wall_x": xs, "mouse_counts": [24, -24],
            "cursor_x": [r["cursor"][0] for r in frames], "mouse_wall_x": wall}


def vertical_edge(im, columns, predicate, minimum):
    pixels = im.load()
    edges = []
    for x in columns:
        y = next((y for y in range(3, im.height - 2)
                  if all(predicate(*pixels[x, y + i]) for i in range(3))), None)
        if y is not None:
            edges.append(y)
    assert len(edges) >= minimum
    return statistics.median(edges)


def check_jumps(archive):
    trials = {}
    for name in ("idle", "jump-one", "jump-two", "idle-two", "jump-three"):
        run = record(archive, name)
        assert run["mode"] == name and run["result"] == "finished"
        assert run["bounds"] == [754, 356, 245, 240]
        rows = run["rows"]
        assert len(rows) == (15 if name in ("idle-two", "jump-three") else 11)
        check_clock(rows, "ns")
        cue = run["cue_ns"]
        assert rows[1]["ns"] < cue < rows[2]["ns"]
        if name.startswith("jump"):
            down, up = run["down"], run["up"]
            assert down["seq"] < up["seq"] < run["release"]["seq"]
            assert down["emissions"] == up["emissions"] == 2
            assert int(down["end_ns"]) == cue < int(up["start_ns"]) <= int(up["end_ns"]) < rows[2]["ns"]
        else:
            assert "down" not in run and "up" not in run
        assert run["release"]["emissions"] == 0 and rows[-1]["ns"] < int(run["release"]["end_ns"])

        # The live reader votes across each horizontal row. Independently locate
        # the first matching run in each column and take the median height.
        for row in rows:
            im = picture(archive, row["file"], (245, 240))
            crate = vertical_edge(im, range(4, 121), lambda r, g, b: r - g < 50 and r > 229 and g > 193 and r - b > 78, 48)
            brick = vertical_edge(im, range(106, 131), lambda r, g, b: 194 <= r <= 215 and 133 <= g <= 155 and 103 <= b <= 123, 19)
            assert abs(crate - row["near"]) <= 2 and abs(brick - row["far"]) <= 1
        base = rows[1]
        assert (base["near"], base["far"]) == (109, 35)
        peak = max(rows[2:], key=lambda r: r["near"])
        assert peak["far"] == max(row["far"] for row in rows)
        high = rows.index(peak)
        near = peak["near"] - base["near"]
        far = peak["far"] - base["far"]
        if name.startswith("idle"):
            assert all((r["near"], r["far"]) == (109, 35) for r in rows)
        else:
            assert near >= 30 and far >= 8
        landing = next((r for r in rows[high + 1:] if r["near"] == 109 and r["far"] == 35), None) if near else None
        trials[name] = {
            "observations": len(rows),
            "maximum_crate_shift_px": near,
            "wall_shift_at_crate_maximum_px": far,
            "first_sample_back_at_both_starting_rows_s": round((landing["ns"] - cue) / 1e9, 2) if landing else None,
            "last_sample_s": round((rows[-1]["ns"] - cue) / 1e9, 2),
        }
    assert trials["jump-three"]["first_sample_back_at_both_starting_rows_s"] is not None
    return trials


if __name__ == "__main__":
    with tarfile.open(HERE / "originals.tar.gz") as archive:
        result = {"horizontal": check_sideways(archive), "vertical": check_jumps(archive)}
    print(json.dumps(result, indent=2))
