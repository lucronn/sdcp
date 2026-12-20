"""Recheck the physical input and the same tower corner on both recordings."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from spectator import read


def ledge(image):
    # The tower's pale horizontal molding against the sky spans at least 15 pixels.
    rgb = np.asarray(image.convert("RGB"))
    pale = rgb[9:58, 146:246].min(axis=2) > 188
    for y in range(len(pale) - 3):
        band = np.all(pale[y:y + 4], axis=0)
        edges = np.diff(np.pad(band.astype(np.int8), 1))
        for a, b in zip(np.flatnonzero(edges == 1), np.flatnonzero(edges == -1), strict=True):
            if b - a >= 15 and a > 0:
                return [146 + int(a), 9 + y]
    return None


def check_view(rows, pictures, path):
    sequence, files = read(path)
    crops = {k: Image.open(BytesIO(raw)).crop((390, 188, 638, 428)) for k, raw in files.items()}
    arrays = {k: np.asarray(im.convert("L"), dtype=np.int16) for k, im in crops.items()}
    start = 0
    measured = []
    for row, picture in zip(rows, pictures, strict=True):
        frame = np.asarray(picture.convert("L"), dtype=np.int16)
        errors = {k: float(np.abs(frame - a).mean()) for k, a in arrays.items()}
        index = min(range(start, len(sequence)), key=lambda i: errors[sequence[i]["picture"]])
        key = sequence[index]["picture"]
        assert errors[key] < 3
        start = index
        position = ledge(crops[key])
        assert position is not None
        delta = max(abs(a-b) for a, b in zip(ledge(picture), position, strict=True))
        measured.append(dict(guest_frame=row["frame"], viewer_seq=sequence[index]["seq"],
                             corner=position, difference_px=delta))
    return measured


def check():
    with tarfile.open(HERE / "guest.tar.gz") as tape:
        def raw(name):
            return tape.extractfile("evidence/" + name).read()

        def load_rows(record, field):
            rows = record[field]
            assert all(a["frame"] < b["frame"] and a["ns"] < b["ns"] for a, b in zip(rows, rows[1:]))
            images = []
            for row in rows:
                image = Image.open(BytesIO(raw(row["file"]))).convert("RGB")
                assert image.size == (248, 240) and sha256(image.tobytes()).hexdigest() == row["rgb_sha256"]
                assert ledge(image) is not None
                images.append(image)
            return rows, images, [ledge(im) for im in images]

        entry, jump, idle, back = [json.loads(raw(n + ".json")) for n in ("entry", "sideways", "idle", "return")]
        assert entry["control"] == {"type":"button", "code":"left"} and entry["down"] < entry["up"]
        assert entry["before"]["timestamp_ns"] < entry["input_start_ns"] < entry["input_end_ns"] < entry["after"]["timestamp_ns"]
        assert jump["result"] == idle["result"] == "finished"
        assert jump["view"] == idle["view"] and jump["bounds"] == idle["bounds"] == back["bounds"]
        starts, jump_images, positions = load_rows(jump, "rows")
        still, _, parked = load_rows(idle, "rows")
        returning, back_images, corrections = load_rows(back, "readings")
        assert len(starts) == len(still) == 17 and len(returning) == 5
        assert starts[-1]["ns"] < still[0]["ns"] < still[-1]["ns"] < returning[0]["ns"]
        assert all(r["surface"] == entry["after"]["surface"] for r in starts + still)
        assert all(point == positions[-1] for point in parked) and "down" not in idle
        assert jump["keys_down"] == [dict(type="key", code=k, state="down") for k in ("KeyD", "Space")]
        down, space, right = (jump[k] for k in ("down", "space_up", "right_up"))
        for release, key in ((space, "Space"), (right, "KeyD")):
            assert release["event"] == dict(type="key", code=key, state="up")
        assert down["seq"] < space["seq"] < right["seq"] < jump["release"]["seq"]
        assert [k["emissions"] for k in (down, space, right, jump["release"])] == [4,2,2,0]
        assert starts[1]["ns"] < int(down["start_ns"]) < int(right["end_ns"]) < starts[2]["ns"]
        assert positions[0] == positions[1] == back["target"] and corrections[0] == positions[-1]
        assert [r["corner"] for r in returning] == corrections and len(back["actions"]) == len(returning)-1
        for a, left, next_row in zip(returning[:-1], back["actions"], returning[1:], strict=True):
            assert left["code"] == "KeyA" and a["corner"][0] < back["target"][0]-2
            lower, upper = left["down"], left["up"]
            assert lower["op"] == upper["op"] == "events" and lower["emissions"] == upper["emissions"] == 2
            assert a["ns"] < int(lower["start_ns"]) < int(upper["end_ns"]) < next_row["ns"]
        assert back["release"]["emissions"] == 0 and back["outcome"] == "move limit reached"
        assert abs(corrections[-1][0] - back["target"][0]) > 2
    j = check_view(starts, jump_images, HERE / "sideways-viewer.tar.xz")
    b = check_view(returning, back_images, HERE / "return-viewer.tar.xz")
    delta = max(row["difference_px"] for row in j + b)
    assert delta <= 1
    return dict(target=back["target"], jump=positions, landing=positions[-1], stationary_readings=len(parked),
                peak_vertical_px=max(y for x,y in positions)-positions[0][1],
                key_ms={k:round((int(r["end_ns"])-int(down["end_ns"]))/1e6,1) for k,r in (("space",space),("right",right))},
                return_positions=corrections, remaining_px=back["target"][0]-corrections[-1][0],
                tolerance_px=2, left_inputs=len(back["actions"]), max_viewer_difference_px=delta,
                viewer_matches=dict(jump=j, correction=b))


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
