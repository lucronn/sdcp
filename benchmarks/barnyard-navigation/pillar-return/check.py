"""Remeasure the same upper brick edge in the saved game pictures."""
from collections import Counter
import json
from pathlib import Path
import tarfile

from PIL import Image

HERE = Path(__file__).resolve().parent
TRIALS = ("fresh-route", "return-right", "pillar-round", "aligned-pillar", "upper-round", "central-round")


def pillar_position(image, window):
    pixels = image.convert("RGB").load()
    votes = Counter()
    for y in (2, 5, 10, 14, 20, 24, 28):
        for x in range(*window):
            before = [pixels[x - dx, y][2] for dx in (2, 3, 4)]
            after = [pixels[x + dx, y][2] for dx in (2, 3, 4)]
            if (pixels[x - 1, y][2] < 107 <= pixels[x, y][2]
                    and sum(before) < 300 and sum(after) > 327):
                votes[x] += 1
    strongest = votes.most_common(2)
    if not strongest or strongest[0][1] < 5:
        return None
    if len(strongest) == 2 and strongest[0][1] - strongest[1][1] < 2:
        return None
    return strongest[0][0]


def read_trials(archive):
    results = {}
    last_frame = 0
    for name in TRIALS:
        raw = json.load(archive.extractfile(f"evidence/{name}.json"))
        assert raw["bounds"] == [430, 345, 250, 160]
        rows = raw["rows"]
        assert len(rows) >= 3 and all("key" not in row for row in rows[:2])
        readings = []
        for i, row in enumerate(rows):
            assert row["frame"] > last_frame
            last_frame = row["frame"]
            if i:
                assert row["observed_ns"] > rows[i - 1]["observed_ns"]
            if "key" in row:
                assert row["key"] in ("KeyA", "KeyD") and row["down"] < row["up"]
                assert rows[i - 1]["observed_ns"] < row["input_start_ns"] < row["input_end_ns"] < row["observed_ns"]
            with Image.open(archive.extractfile("evidence/" + row["file"])) as im:
                assert im.size == (250, 160)
                x = pillar_position(im, (47, 158) if name == "central-round" else (84, 235))
            readings.append(dict(file=row["file"], seconds=round((row["observed_ns"] - rows[1]["observed_ns"]) / 1e9, 3),
                                 x=x, key=row.get("key"), reported_x=row.get("x")))
        ref = readings[1]["x"]
        assert ref is not None
        for reading in readings:
            reading["shift"] = reading["x"] - ref if reading["x"] is not None else None
        stops = []
        for leg, target in zip(raw.get("legs", []), raw.get("requested_offsets", [])):
            i = leg["confirmed_row"]
            pair = readings[i - 1:i + 1]
            assert i > 1 and pair[-1]["key"] is None and pair[-1]["seconds"] - pair[0]["seconds"] >= .44
            verified = all(r["shift"] is not None and abs(r["shift"] - target) <= raw["tolerance"] for r in pair)
            stops.append(dict(target=target, shift=readings[i]["shift"], verified=verified, row=i))
        results[name] = dict(outcome=raw["result"], controls=sum(r["key"] is not None for r in readings),
                             seconds=readings[-1]["seconds"], stops=stops, rows=readings)
    assert json.load(archive.extractfile("evidence/input-after.json"))["leased"] is False
    first_stop, = results["aligned-pillar"]["stops"]
    assert not first_stop["verified"] and abs(first_stop["shift"] - first_stop["target"]) > 3
    finish = results["central-round"]
    assert len(finish["stops"]) == 2 and all(stop["verified"] for stop in finish["stops"])
    assert finish["stops"][1]["shift"] == 0 and finish["controls"] == 4
    return results


if __name__ == "__main__":
    with tarfile.open(HERE / "originals.tar.gz") as archive:
        print(json.dumps(read_trials(archive), indent=2))
