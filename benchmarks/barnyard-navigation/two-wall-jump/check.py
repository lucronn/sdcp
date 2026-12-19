"""Remeasure two masonry edges in native Magadeath compositor crops."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import json
import statistics
import tarfile

from PIL import Image

HERE = Path(__file__).resolve().parent


def read(archive, name):
    return archive.extractfile("evidence/" + name).read()


def wall(image, columns):
    pixels = image.load()
    marks = []
    for x in columns:
        mark = next(y for y in range(85, 213)
                    if all(pixels[x, y + j][1] >= 125 and pixels[x, y + j][2] >= 100 for j in range(3)))
        marks.append(mark)
    if max(marks) - min(marks) > 1:
        return None
    return round(statistics.median(marks))


def measure(archive, mode):
    record = json.loads(read(archive, mode + ".json"))
    rows = record["rows"]
    assert record["release"]["emissions"] == 0
    if record["result"] == "respawn screen visible":
        assert mode == "idle" and not rows and "down" not in record
        return {"result": record["result"], "frames": []}
    assert record["result"] == "finished" and record["bounds"] == [390, 268, 248, 240]
    assert len(rows) == 17 and all(a["ns"] < b["ns"] and a["frame"] < b["frame"] for a,b in zip(rows, rows[1:]))
    cue = record["cue_ns"]
    result = {"result": record["result"], "frames": []}
    if mode == "jump-one":
        down, up = record["down"], record["up"]
        assert down["seq"] < up["seq"] and down["emissions"] == up["emissions"] == 2
        assert rows[1]["ns"] < int(down["start_ns"]) <= cue <= int(up["start_ns"]) < int(up["end_ns"]) < rows[2]["ns"]
        result["held_ms"] = round((int(up["end_ns"]) - cue) / 1e6, 1)
    else:
        assert "down" not in record and "up" not in record
    for row in rows:
        with Image.open(BytesIO(read(archive, row["file"]))) as im:
            assert im.size == (248,240)
            rgb = im.convert("RGB")
            near, far = wall(rgb, range(4,24)), wall(rgb, range(114,146))
        result["frames"].append({"file": row["file"], "frame":row["frame"],
                                  "seconds":round((row["ns"]-cue)/1e9,3), "near":near, "far":far})
    first, second, *later = result["frames"]
    assert (first["near"], first["far"]) == (second["near"], second["far"])
    result["start"] = [second["near"], second["far"]]
    result["readable_frames"] = [sum(r[k] is not None for r in result["frames"]) for k in ("near", "far")]
    result["max_shift"] = [max(r[k] for r in later)-second[k] if count == len(rows) else None
                           for k, count in zip(("near", "far"), result["readable_frames"])]
    result["end"] = [later[-1]["near"], later[-1]["far"]]
    return result


def entry(jump):
    with tarfile.open(HERE / "entry.tar.gz") as archive:
        receipt = json.loads(read(archive, "fresh-respawn-0530.json"))
        before, after = (receipt[k] for k in ("before", "after"))
        assert receipt["control"] == {"type":"button", "code":"left"} and receipt["down"] < receipt["up"]
        assert before["surface"] == after["surface"] and before["view"] == after["view"] == jump["view"]
        assert before["frame"] < after["frame"] < jump["rows"][0]["frame"]
        assert before["timestamp_ns"] <= receipt["input_start_ns"] < receipt["input_end_ns"] < after["timestamp_ns"] < jump["rows"][0]["ns"]
        for picture in (before,after):
            with Image.open(BytesIO(read(archive, picture["file"]))) as image:
                assert image.size == (250,170)
                assert sha256(image.convert("RGBA").tobytes()).hexdigest() == picture["sha256"]
        assert before["sha256"] != after["sha256"]
        return {"button":receipt["control"]["code"], "before":before["frame"], "after":after["frame"],
                "first_jump_observation":jump["rows"][0]["frame"]}


if __name__ == "__main__":
    with tarfile.open(HERE / "originals.tar.gz") as archive:
        result = {mode: measure(archive, mode) for mode in ("jump-one", "idle")}
        result["entry"] = entry(json.loads(read(archive,"jump-one.json")))
    print(json.dumps(result, indent=2))
