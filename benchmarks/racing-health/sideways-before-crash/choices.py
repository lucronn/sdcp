"""Register each sideways key from the original camera, request and organizer timeline."""

import json
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROAD = "width06"
SEED = 259721
CASES = ("control", "first-life", "second-life")


def registered(folder):
    read = lambda name: json.loads((folder / name).read_bytes())
    assert read("practice.json")["practice_racing_layout"]["seed"] == SEED
    turns = {t["frame"]: t for t in map(json.loads, (folder / "turns.jsonl").read_bytes().splitlines())}
    packets = {
        p["frame"]: p for p in map(json.loads, (folder / "packets.jsonl").read_bytes().splitlines())
    }
    assert len(turns) == len(packets) == 599
    result = {}
    for life, (name, tick, crash, side) in enumerate(
        (("first-life", 752, 758, "ArrowRight"), ("second-life", 1512, 1517, "ArrowLeft")), 1
    ):
        t, p = turns[tick], packets[tick + 4]
        raw = (folder / "pictures" / (t["image_sha256"] + ".jpg")).read_bytes()
        assert sha256(raw).hexdigest() == packets[tick]["image"] == t["image_sha256"]
        up, lateral, neutral = t["params"]["steps"]
        assert t["tool"] == "sequence" and up == {"keys": ["ArrowUp"], "duration_frames": 4 - life}
        assert lateral == {"keys": [side], "duration_frames": 1} and neutral == {
            "keys": [],
            "duration_frames": 0,
        }
        programs = [
            next((s["keys"] for s in p["program"] if s["start_frame"] <= f < s["end_frame"]), [])
            for f in range(tick + 4, tick + 8)
        ]
        updated = [[side]] + [["ArrowUp"]] * up["duration_frames"] + [[]] * (life - 1)
        assert p["last_action"]["ok"] and programs == [["ArrowUp"]] * up["duration_frames"] + [[side]] + [
            []
        ] * (life - 1)
        assert tick + 4 + programs.index([side]) == crash + 1
        result[name] = dict(
            life=life,
            frame=tick,
            image=t["image_sha256"],
            crash=crash,
            initial=["sequence", t["params"]],
            replacement=["sequence", {"steps": [lateral, up, neutral]}],
            original_keys=programs,
            replacement_keys=updated,
        )
    return result
