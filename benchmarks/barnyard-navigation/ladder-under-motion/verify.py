"""Check the game's physical inputs, independent ladder rails and public video."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile

import numpy as np
from PIL import Image

from rungs import center, runs

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "sideways-jump"))
from patch_motion import follow
from spectator import read


def rail_centers(image):
    # The two dark vertical supports are separate from the horizontal gold rungs.
    pixels = np.asarray(image, dtype=float)
    shade = pixels[image.height // 2:, :, 1:].mean(axis=2)
    spans = [(a + b - 1) / 2 for a, b in runs((shade < 65).mean(axis=0) > .5)
             if 2 <= b - a <= 15]
    return [float(x) for x in spans] if len(spans) == 2 else []


def verify():
    with tarfile.open(HERE / "round.tar.gz") as tape:
        assert tape.extractfile("rungs.py").read() == (HERE / "rungs.py").read_bytes()

        def contents(name):
            return tape.extractfile("evidence/" + name).read()

        def picture(name):
            return Image.open(BytesIO(contents(name))).convert("RGB")

        entry = json.loads(contents("entry.json"))
        assert entry["control"] == {"type": "button", "code": "left"} and entry["down"] < entry["up"]
        last = entry["after"]["timestamp_ns"]
        assert entry["before"]["timestamp_ns"] < entry["input_start_ns"] < entry["input_end_ns"] < last
        for stage in ("before", "after"):
            data = entry[stage]
            assert sha256(picture(data["file"]).convert("RGBA").tobytes()).hexdigest() == data["sha256"]
        trials = {}
        for name in ("right", "left", "sideways", "ladder-left", "ladder-right", "rungs-right", "rungs-left"):
            record = json.loads(contents(name + ".json"))
            rows = record["rows"]
            if name == "sideways":
                assert record["result"] == "finished"
                down, space, right = [record[k] for k in ("down", "space_up", "right_up")]
                assert record["keys_down"] == [{"type": "key", "code": key, "state": "down"} for key in ("KeyD", "Space")]
                assert space["event"]["code"] == "Space" and right["event"]["code"] == "KeyD"
                assert space["event"]["state"] == right["event"]["state"] == "up"
                assert down["seq"] < space["seq"] < right["seq"] < record["release"]["seq"]
                cue = record["cue_ns"]
                assert last < rows[0]["ns"] < rows[1]["ns"] < int(down["start_ns"]) <= cue
                assert cue < int(space["start_ns"]) <= int(space["end_ns"]) < int(right["start_ns"])
                assert int(right["end_ns"]) < rows[2]["ns"]
                assert all(a["ns"] < b["ns"] and a["frame"] < b["frame"] for a, b in zip(rows, rows[1:]))
                last = rows[-1]["ns"]
                images = [picture(r["file"]) for r in rows]
                assert all(sha256(im.tobytes()).hexdigest() == r["rgb_sha256"] for im, r in zip(images, rows))
                paths = follow(images, [[r["cursor"][0]-390, r["cursor"][1]-268] for r in rows])
                landed = {}
                for key, offsets in paths.items():
                    if None in offsets or max(map(abs, offsets[1])) > 1:
                        continue
                    peak = max(offsets[2:], key=lambda offset: offset[1])
                    end = offsets[-1]
                    if peak[0] <= -3 and peak[1] >= 3 and end[0] <= -3 and abs(end[1]) <= 2:
                        landed[key] = {"peak": peak, "last": end}
                assert len(landed) >= 3
                trials[name] = {"space_ms": round((int(space["end_ns"]) - cue) / 1e6, 1),
                                "right_ms": round((int(right["end_ns"]) - cue) / 1e6, 1),
                                "pictured_landings": landed}
                continue
            assert last < rows[0]["observed_ns"]
            controls = []
            for i, row in enumerate(rows):
                if i:
                    assert rows[i-1]["frame"] < row["frame"] and rows[i-1]["observed_ns"] < row["observed_ns"]
                if "key" in row:
                    assert i and rows[i-1]["observed_ns"] < row["input_start_ns"] < row["input_end_ns"] < row["observed_ns"]
                    assert row["down"] < row["up"] and row["key"] in ("KeyA", "KeyD")
                    controls.append(row["key"])
            last = rows[-1]["observed_ns"]
            trial = {"result": record["result"], "keys": controls, "controller_x": [row["x"] for row in rows]}
            if name.startswith(("ladder-", "rungs-")):
                assert record["bounds"] == [80, 280, 250, 160]
                images = [picture(row["file"]) for row in rows]
                trial["rails"] = [rail_centers(im) for im in images]
                trial["rungs_x"] = [center(im, (r["cursor"][0]-80, r["cursor"][1]-280)) for im, r in zip(images, rows)]
                if name.startswith("rungs-"):
                    assert trial["rungs_x"] == trial["controller_x"]
                trial["seconds"] = round((last-rows[0]["observed_ns"])/1e9, 2)
            trials[name] = trial

    final = trials["rungs-left"]
    assert final["result"] == "returned" and final["keys"] == ["KeyA", "KeyD"]
    assert final["rungs_x"][0] == final["rungs_x"][1] == final["rungs_x"][-1]
    rails = final["rails"]
    assert all(len(pair) == 2 for pair in rails)
    assert all(away-start >= 8 and abs(end-start) <= 1 for start, away, end in zip(rails[1], rails[2], rails[-1]))
    frames, pictures = read(HERE / "spectator.tar.xz")
    def measured(jpeg):
        game = Image.open(BytesIO(jpeg))
        return center(game.crop((80, 200, 330, 360)))
    observed = {digest: measured(jpeg) for digest, jpeg in pictures.items()}
    sequence = [observed[r["picture"]] for r in frames]
    start, away = final["rungs_x"][1:3]
    assert sequence[0] == sequence[-1] == start
    assert away in sequence and sequence.index(away) < len(sequence)-1
    return {"trials": trials, "viewer": {"frames": len(frames), "different_images": len(pictures),
            "duration_s": round((frames[-1]["ns"]-frames[0]["ns"])/1e9, 2),
            "start_x": start, "outbound_x": away, "last_x": sequence[-1]}}


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
