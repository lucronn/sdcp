"""Recheck the two stationary structures and both ladder rails from the original crops."""
import json
import statistics
import tarfile
from io import BytesIO
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent


def read(tape, name):
    return tape.extractfile("evidence/" + name).read()


def picture(tape, name):
    with Image.open(BytesIO(read(tape, name))) as image:
        assert image.size == (248, 240)
        return image.convert("RGB")


def masonry(image, columns):
    pixels = image.load()
    heights = []
    for x in columns:
        edge = next((y for y in range(81, 202)
                     if max(pixels[x, y-1][1:]) < 96
                     and all(pixels[x, y+i][1] > 124 and pixels[x, y+i][2] >= 100 for i in range(3))), None)
        if edge is None:
            return None
        heights.append(edge)
    return round(statistics.median(heights)) if max(heights)-min(heights) <= 3 else None


def rails(image):
    pixels = image.load()
    groups = []
    for x in range(36, 125):
        count = sum(max(pixels[x,y])-min(pixels[x,y]) < 29 and 60 < pixels[x,y][1] < 190
                    for y in range(143,175))
        if count < 18:
            continue
        if groups and groups[-1][-1] == x-1:
            groups[-1].append(x)
        else:
            groups.append([x])
    assert len(groups) == 2 and all(1 <= len(group) <= 6 for group in groups)
    return [group[0] for group in groups]


def check():
    with tarfile.open(HERE / "originals.tar.gz") as tape:
        def record(name):
            return json.loads(read(tape, name + ".json"))
        jump = record("jump-one")
        entry = record("entry")
        assert entry["control"] == {"type":"button", "code":"left"}
        assert entry["before"]["timestamp_ns"] < entry["input_start_ns"] < entry["input_end_ns"] < entry["after"]["timestamp_ns"] < jump["rows"][0]["ns"]
        result = {}
        for name in ("jump-one", "idle"):
            data = record(name)
            frames = data["rows"]
            assert data["result"] == "finished" and len(frames) == 17 and data["release"]["emissions"] == 0
            assert all(a["ns"] < b["ns"] and a["frame"] < b["frame"] for a,b in zip(frames,frames[1:]))
            if name == "jump-one":
                assert data["down"]["emissions"] == data["up"]["emissions"] == 2
                assert frames[1]["ns"] < int(data["down"]["start_ns"]) <= data["cue_ns"] < int(data["up"]["end_ns"]) < frames[2]["ns"]
            else:
                assert "down" not in data and "up" not in data
            rows = []
            for frame in frames:
                im = picture(tape, frame["file"])
                rows.append(dict(t=round((frame["ns"]-data["cue_ns"])/1e9,3), near=masonry(im,range(6,16)), far=masonry(im,range(180,195))))
            assert all(r["near"] is not None and r["far"] is not None for r in rows[1:])
            result[name] = dict(frames=rows, peak_shift=[max(r[k] for r in rows[1:])-rows[1][k] for k in ("near","far")],
                                end_shift=[rows[-1][k]-rows[1][k] for k in ("near","far")])
            if name == "jump-one":
                result[name]["held_ms"] = round((int(data["up"]["end_ns"])-data["cue_ns"])/1e6,1)
        for name in ("ladder-out-and-back", "ladder-settled"):
            data = record(name)
            rows = data["rows"]
            assert all(a["observed_ns"] < b["observed_ns"] and a["frame"] < b["frame"] for a,b in zip(rows,rows[1:]))
            for prev, row in zip(rows, rows[1:]):
                if "key" in row:
                    assert row["down"] < row["up"] and prev["observed_ns"] < row["input_start_ns"] < row["input_end_ns"] < row["observed_ns"]
            result[name] = dict(result=data["result"],keys=[r["key"] for r in rows if "key" in r],
                                ranges=[rails(picture(tape,r["file"])) for r in rows],centers=[r["x"] for r in rows],
                                elapsed_s=round((rows[-1]["observed_ns"]-rows[1]["observed_ns"])/1e9,3))
        stopped = record("fresh-strafe")
        assert all("key" not in r and r["x"] is None for r in stopped["rows"])
        result["texture_first_attempt"] = stopped["result"]
        return result


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
