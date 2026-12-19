"""Reconcile the simultaneous physical keys with stationary scene patches."""

from hashlib import sha256
from io import BytesIO
from itertools import pairwise
import json
from pathlib import Path
import tarfile

from PIL import Image
from patch_motion import follow

HERE = Path(__file__).resolve().parent


def analyze(archive):
    with tarfile.open(archive) as tape:

        def read(name):
            return tape.extractfile("evidence/" + name).read()

        entry = json.loads(read("entry.json"))
        assert entry["control"] == {"type": "button", "code": "left"} and entry["down"] < entry["up"]
        assert (
            entry["before"]["timestamp_ns"]
            < entry["input_start_ns"]
            < entry["input_end_ns"]
            < entry["after"]["timestamp_ns"]
        )
        for state in (entry["before"], entry["after"]):
            im = Image.open(BytesIO(read(state["file"]))).convert("RGBA")
            assert sha256(im.tobytes()).hexdigest() == state["sha256"]
        idle, jump = [json.loads(read(s + ".json")) for s in ("idle", "sideways")]
        assert idle["result"] == jump["result"] == "finished"
        assert idle["bounds"] == jump["bounds"] == [390, 268, 248, 240] and idle["view"] == jump["view"]
        assert "down" not in idle and idle["release"]["emissions"] == jump["release"]["emissions"] == 0
        assert jump["keys_down"] == [
            {"type": "key", "code": k, "state": "down"} for k in ("KeyD", "Space")
        ]
        down, space, right = [jump[k] for k in ("down", "space_up", "right_up")]
        assert space["event"] == {"type": "key", "code": "Space", "state": "up"}
        assert right["event"] == {"type": "key", "code": "KeyD", "state": "up"}
        assert down["seq"] < space["seq"] < right["seq"] < jump["release"]["seq"]
        assert down["emissions"] >= 3 and space["emissions"] == right["emissions"] == 2
        assert int(down["end_ns"]) == jump["cue_ns"] < int(space["start_ns"]) < int(right["start_ns"])
        assert (
            jump["rows"][1]["ns"] < int(down["start_ns"]) and int(right["end_ns"]) < jump["rows"][2]["ns"]
        )
        rows = idle["rows"] + jump["rows"]
        assert len(idle["rows"]) == len(jump["rows"]) == 17
        assert entry["after"]["timestamp_ns"] < rows[0]["ns"]
        assert all(a["ns"] < b["ns"] and a["frame"] < b["frame"] for a, b in pairwise(rows))
        assert all(r["surface"] == entry["after"]["surface"] for r in rows)
        images = []
        cursors = []
        for r in rows:
            im = Image.open(BytesIO(read(r["file"]))).convert("RGB")
            assert im.size == (248, 240) and sha256(im.tobytes()).hexdigest() == r["rgb_sha256"]
            images.append(im)
            cursors.append([r["cursor"][0] - 390, r["cursor"][1] - 268])
    tracks = follow(images, cursors)
    n = len(idle["rows"])
    steady = {}
    for key, offsets in tracks.items():
        if None in offsets or any(max(abs(x), abs(y)) > 1 for x, y in offsets[: n + 2]):
            continue
        moves = offsets[n + 2 :]
        overlap = [i for i, (x, y) in enumerate(moves) if x <= -3 and y >= 3]
        if not overlap or max(abs(v[1]) for v in moves[-2:]) > 2 or max(v[0] for v in moves[-2:]) > -3:
            continue
        top = max(range(len(moves)), key=lambda i: moves[i][1])
        steady[key] = dict(
            idle_range=[[min(a), max(a)] for a in zip(*offsets[:n])],
            first_joint_s=round((jump["rows"][2 + overlap[0]]["ns"] - jump["cue_ns"]) / 1e9, 3),
            peak_s=round((jump["rows"][2 + top]["ns"] - jump["cue_ns"]) / 1e9, 3),
            at_peak=moves[top],
            final=moves[-1],
            offsets=offsets,
        )
    return (
        dict(
            frames=dict(idle=len(idle["rows"]), joint=len(jump["rows"])),
            control_ms=dict(
                space=round((int(space["end_ns"]) - jump["cue_ns"]) / 1e6, 2),
                right=round((int(right["end_ns"]) - jump["cue_ns"]) / 1e6, 2),
            ),
            tested=len(tracks),
            complete=sum(None not in a for a in tracks.values()),
            matching=steady,
        ),
        images,
        rows,
    )


if __name__ == "__main__":
    print(json.dumps(analyze(HERE / "originals.tar.gz")[0], indent=2))
