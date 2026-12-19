"""Remeasure the crate in the archived game crops and check the issued movement."""

import io
import json
from pathlib import Path
from statistics import median
import tarfile

from PIL import Image


HERE = Path(__file__).resolve().parent


def original(archive, name):
    with archive.extractfile("evidence/" + name) as stream:
        return stream.read()


def crate_edge(image):
    pixels = image.convert("RGB").load()

    def face(x, y):
        r, g, b = pixels[x, y]
        return 190 <= r <= 210 and 150 <= g <= 170 and 123 <= b <= 143 and 32 <= r-g <= 46

    edges = [
        next(x for x in range(28, 183) if all(face(x+d, y) for d in range(4)))
        for y in range(149, 160)
    ]
    assert max(edges) - min(edges) <= 1
    return int(median(edges))


def read_trial(archive, name):
    trial = json.loads(original(archive, name + ".json"))
    rows = trial["rows"]
    assert trial["bounds"] == [430, 345, 250, 160]
    assert trial["reference_top_left"] == [91, 112]
    assert all(row["cursor"] == rows[0]["cursor"] and row["cursor"][1] > 505 for row in rows)
    assert "key" not in rows[0] and "key" not in rows[1] and "key" not in rows[-1]
    readings = []
    last_up = 0
    for i, row in enumerate(rows):
        if i:
            prior = rows[i-1]
            assert prior["frame"] < row["frame"] and prior["observed_ns"] < row["observed_ns"]
        if "key" in row:
            assert row["key"] in ("KeyA", "KeyD")
            assert last_up < row["down"] < row["up"]
            assert prior["observed_ns"] < row["input_start_ns"] < row["input_end_ns"] < row["observed_ns"]
            last_up = row["up"]
        with Image.open(io.BytesIO(original(archive, row["file"]))) as image:
            assert image.size == (250, 160)
            edge = crate_edge(image)
        readings.append(dict(file=row["file"], frame=row["frame"], key=row.get("key"),
                             seconds=round((row["observed_ns"]-rows[1]["observed_ns"])/1e9, 3),
                             crate_x=edge, tracker_x=row["x"]))
    for reading in readings:
        reading["offset_px"] = reading["crate_x"] - readings[1]["crate_x"]
        tracker_shift = reading["tracker_x"] - readings[1]["tracker_x"]
        assert abs(reading["offset_px"]-tracker_shift) <= 3
    return trial, readings


def check():
    with tarfile.open(HERE / "originals.tar.gz") as archive:
        respawn = json.loads(original(archive, "respawn.json"))
        assert respawn["control"] == {"type": "button", "code": "left"}
        assert respawn["before"]["surface"] == respawn["after"]["surface"] == "9"
        assert respawn["before"]["timestamp_ns"] < respawn["input_start_ns"] < respawn["input_end_ns"] < respawn["after"]["timestamp_ns"]
        assert respawn["before"]["sha256"] != respawn["after"]["sha256"]

        warmups = {}
        for side, key in (("right", "KeyD"), ("left", "KeyA")):
            trial, frames = read_trial(archive, "strafe-" + side)
            assert trial["result"] == "returned" and frames[2]["key"] == key
            assert frames[-1]["offset_px"] == 0
            warmups[side] = dict(first_step_px=frames[2]["offset_px"],
                                 final_offset_px=frames[-1]["offset_px"],
                                 corrections=sum(f["key"] is not None for f in frames)-1)

        route, frames = read_trial(archive, "route-one")
        assert route["requested_offsets"] == [24, 0] and route["tolerance"] == 3
        assert route["result"] == "both stops confirmed"
        rows = route["rows"]
        assert respawn["after"]["timestamp_ns"] < rows[0]["observed_ns"]
        assert rows[2]["phase"] == "calibrate" and rows[2]["key"] == "KeyA"
        assert rows[2]["x"] - rows[1]["x"] >= 6
        stops = []
        previous_stop = 2
        for leg, label, offset in zip(route["legs"], ("out", "home"), (24, 0), strict=True):
            idx = leg["confirmed_row"]
            goal = rows[1]["x"] + offset
            assert leg["phase"] == label and leg["goal_x"] == goal
            assert previous_stop < idx and "key" not in rows[idx]
            for i in range(previous_stop+1, idx+1):
                assert rows[i]["phase"] == label and rows[i]["goal_x"] == goal
                if "key" in rows[i]:
                    error = goal - rows[i-1]["x"]
                    assert abs(error) > 3 and rows[i]["key"] == ("KeyA" if error > 0 else "KeyD")
            assert all(abs(rows[i]["x"]-goal) <= 3 for i in (idx-1, idx))
            assert rows[idx]["observed_ns"] - rows[idx-1]["observed_ns"] >= 450_000_000
            observed = frames[idx]["offset_px"]
            assert abs(observed-offset) <= 3
            stops.append(dict(goal_px=offset, observed_px=observed, seconds=frames[idx]["seconds"]))
            previous_stop = idx
        assert previous_stop == len(rows)-1
        return dict(warmups=warmups, stops=stops, maximum_offset_px=max(f["offset_px"] for f in frames),
                    keypresses=sum(f["key"] is not None for f in frames), frames=frames)


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
