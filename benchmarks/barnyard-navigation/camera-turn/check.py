"""Remeasure the camera turns from the original guest crops and kernel receipts."""

import hashlib
import io
import json
import tarfile
from pathlib import Path
from statistics import median

from PIL import Image

HERE = Path(__file__).resolve().parent


def read(archive, directory, name):
    member = (Path(directory) / "evidence" / name).as_posix()
    return archive.extractfile(member).read()


def picture(archive, directory, name):
    with Image.open(io.BytesIO(read(archive, directory, name))) as image:
        return image.convert("RGB")


def edges(image):
    assert image.size == (246, 160)
    pixels = image.load()
    columns = [median(pixels[x, y][0] for y in range(32, 84)) for x in range(image.width)]
    left = next((x for x in range(1, 67) if max(columns[x:x + 7]) < 125
                 and min(columns[max(0, x - 3):x]) >= 117), None)
    wall = next((x for x in range(111, 220) if min(columns[x:x + 6]) > 145
                 and max(columns[x - 10:x - 2]) < 145), None)
    return left, wall


def blue_grey_fraction(image, x):
    colors = [image.getpixel((i, y)) for i in range(x, x + 6) for y in range(32, 84, 2)]
    return sum(130 <= red <= 212 and blue - red >= 5 for red, green, blue in colors) / len(colors)


def check_click(archive, name):
    record = json.loads(read(archive, "", name + ".json"))
    assert record["control"] == {"type": "button", "code": "left"} and record["down"] < record["up"]
    before, after = record["before"], record["after"]
    assert before["timestamp_ns"] < record["input_start_ns"] < record["input_end_ns"] < after["timestamp_ns"]
    assert before["frame"] < after["frame"] and before["surface"] == after["surface"] == "9"
    for row in (before, after):
        image = picture(archive, "", row["file"])
        assert image.size == (250, 170)
        assert hashlib.sha256(image.convert("RGBA").tobytes()).hexdigest() == row["sha256"]
    return before["timestamp_ns"], after["timestamp_ns"]


def trial(archive, directory, keys):
    run = json.loads(read(archive, directory, "look.json"))
    rows = run["frames"]
    assert run["bounds"] == [722, 288, 246, 160]
    assert all(a["ns"] < b["ns"] and a["frame"] < b["frame"] for a, b in zip(rows, rows[1:]))
    assert all(row["surface"] == "9" and row["cursor"] == rows[0]["cursor"] for row in rows)
    assert [control["dx"] for control in run["inputs"]] == keys
    assert rows[-1]["ns"] < int(run["release"]["end_ns"]) and run["release"]["emissions"] == 0
    previous_frame = 0
    for control in run["inputs"]:
        start, end = int(control["start_ns"]), int(control["end_ns"])
        index = next(i for i, row in enumerate(rows) if row["ns"] > end)
        assert index > previous_frame and rows[index - 1]["ns"] < start <= end < rows[index]["ns"]
        assert control["emissions"] == 3 and control["seq"] < run["release"]["seq"]
        previous_frame = index
    images = [picture(archive, directory, row["file"]) for row in rows]
    return run, images, [edges(image) for image in images]


def check():
    with tarfile.open(HERE / "originals.tar.gz") as archive:
        _, respawn_end = check_click(archive, "spawn")
        focus_start, focus_end = check_click(archive, "field")
        assert respawn_end < focus_start
        result = {}
        for directory, dx, name, expected in (
            ("", 24, "right_24", [(34, 172), (34, 172), (5, 137), (34, 173)]),
            ("half", -12, "left_12", [(34, 173), (34, 173), (50, 191), (34, 173)]),
        ):
            run, _, measured = trial(archive, directory, [dx, -dx])
            assert run["result"] == "finished" and focus_end < run["frames"][0]["ns"]
            assert measured == expected
            result[name] = {"mouse_counts": [dx, -dx], "building_edges_px": measured}

        stopped, images, measured = trial(archive, "target", [6])
        assert stopped["result"] == "calibration did not turn the view"
        assert measured[-1] == (27, 132) and blue_grey_fraction(images[-1], 132) == 0
        result["occluded_attempt"] = {"mouse_counts": [6], "reported_edge_px": 132, "brick_fraction_at_edge": 0}

        run, images, measured = trial(archive, "confirmed", [6, 11, -17])
        assert run["result"] == "finished" and run["goals"] == [138, 164]
        assert all(row["wall"] == wall and blue_grey_fraction(image, wall) >= .75
                   for row, image, (_, wall) in zip(run["frames"], images, measured, strict=True))
        assert measured == [(27, 164)] * 4 + [(19, 155)] * 2 + [(6, 139)] * 2 + [(27, 164)] * 2
        assert [run["out"], run["back"]] == [139, 164]
        for i, control in enumerate(run["inputs"]):
            start, end = int(control["start_ns"]), int(control["end_ns"])
            previous, first, second = run["frames"][3 + 2 * i:6 + 2 * i]
            assert previous["ns"] < start <= end < first["ns"] < second["ns"]
        positions = [measured[i][1] for i in (3, 5, 7, 9)]
        initial, probe, outward, returned = positions
        commands = [entry["dx"] for entry in run["inputs"]]
        probe_gain = (probe - initial) / commands[0]
        outward_gain = (outward - probe) / commands[1]
        assert round((run["goals"][0] - probe) / probe_gain) == commands[1]
        assert round((run["goals"][1] - outward) / outward_gain) == commands[2]
        elapsed = (run["frames"][-1]["ns"] - run["frames"][0]["ns"]) / 1e9
        result["requested_turn_and_return"] = {
            "requested_left_px": initial - run["goals"][0], "measured_left_px": initial - outward,
            "return_error_px": abs(returned - initial), "building_corner_x": positions,
            "independent_left_edge_x": [measured[i][0] for i in (3, 5, 7, 9)],
            "mouse_counts": commands, "elapsed_vm_seconds": round(elapsed, 2),
        }
        return result


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
