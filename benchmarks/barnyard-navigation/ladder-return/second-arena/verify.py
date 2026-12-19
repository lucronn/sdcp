"""Recheck the rescanned ladder, foreground pillar, jump and idle control."""
import hashlib
import json
import sys
import tarfile
from itertools import groupby
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from check import masonry, picture, read


def intervals(values):
    return [list(group) for found, group in groupby(range(len(values)), key=values.__getitem__) if found]


def rail_edges(image):
    pixels = image.load()
    counts = []
    for x in range(81):
        column = [pixels[x, y] for y in range(133, 172)]
        counts.append(x >= 8 and sum(max(c) - min(c) < 28 and 58 < c[1] < 190 for c in column) >= 22)
    rails = intervals(counts)
    assert len(rails) == 2 and all(1 <= len(rail) <= 5 for rail in rails)
    return [rail[0] for rail in rails]


def pillar_edge(image):
    edges = []
    pixels = image.load()
    for y in range(66, 115, 8):
        row = [pixels[x, y] for x in range(image.width)]
        grey = [g >= 92 and 8 <= r - g <= 24 and 3 <= g - b <= 14 for r, g, b in row]
        bands = [group for group in intervals(grey) if len(group) >= 65]
        assert len(bands) == 1
        edges.append(bands[0][0])
    assert max(edges) - min(edges) <= 1
    return int(median(edges))


def check():
    with tarfile.open(HERE / "originals.tar.gz") as tape, tarfile.open(HERE.parent / "originals.tar.gz") as first:
        controller = tape.extractfile("ladder_settled.py").read()
        assert controller == first.extractfile("ladder_settled.py").read()
        output = {"controller_sha256": hashlib.sha256(controller).hexdigest()}

        def record(name):
            return json.loads(read(tape, name + ".json"))

        entry = record("entry")
        assert entry["control"] == {"type": "button", "code": "left"}
        assert entry["before"]["frame"] < entry["after"]["frame"]
        assert entry["before"]["timestamp_ns"] < entry["input_start_ns"] < entry["input_end_ns"] < entry["after"]["timestamp_ns"]
        previous = entry["after"]["timestamp_ns"]
        for mode in ("jump-one", "idle"):
            action = record(mode)
            frames = action["rows"]
            assert action["result"] == "finished" and len(frames) == 17
            assert int(action["release"]["emissions"]) == 0 and previous < frames[0]["ns"]
            assert all(a["ns"] < b["ns"] and a["frame"] < b["frame"] for a, b in zip(frames, frames[1:]))
            previous = int(action["release"]["end_ns"])
            assert frames[-1]["ns"] < previous
            heights = [masonry(picture(tape, row["file"]), range(6, 16)) for row in frames]
            assert None not in heights
            output[mode] = {"observations": len(frames), "wall_rows": heights}
            if mode == "jump-one":
                down, up = action["down"], action["up"]
                assert int(down["emissions"]) == int(up["emissions"]) == 2
                assert frames[1]["ns"] < int(down["start_ns"]) <= action["cue_ns"] < int(up["end_ns"]) < frames[2]["ns"]
                output[mode]["key_hold_ms"] = round((int(up["end_ns"]) - action["cue_ns"]) / 1e6, 2)
            else:
                assert "down" not in action and "up" not in action

        trial = record("repeat-ladder")
        rows = trial["rows"]
        assert trial["result"] == "returned" and previous < rows[0]["observed_ns"]
        assert [row.get("key") for row in rows] == [None, None, "KeyA", "KeyD", "KeyD", None]
        start = rows[1]["observed_ns"]
        positions = []
        for index, row in enumerate(rows):
            if index:
                prior = rows[index - 1]
                assert row["observed_ns"] > prior["observed_ns"] and row["frame"] > prior["frame"]
                if "key" in row:
                    assert row["down"] < row["up"]
                    assert prior["observed_ns"] < row["input_start_ns"] < row["input_end_ns"] < row["observed_ns"]
            image = picture(tape, row["file"])
            positions.append({"seconds": round((row["observed_ns"] - start) / 1e9, 3),
                              "key": row.get("key"), "rung_center": row["x"],
                              "rails": rail_edges(image), "pillar": pillar_edge(image)})
        assert positions[0]["rails"] == positions[1]["rails"]
        assert positions[2]["rails"][0] >= positions[1]["rails"][0] + 8
        assert positions[-1]["rails"] == positions[-2]["rails"] == positions[1]["rails"]
        assert positions[-1]["pillar"] == positions[1]["pillar"]
        output["ladder"] = positions
        return output


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
