"""Bind the two alternative steering replies to the selected player's original game pictures."""
from hashlib import sha256
from pathlib import Path
import sys

from original import HERE, read, rows


def registered(race):
    proof = read(HERE / "original.json")["roads"]["width05"]
    packets = {p["frame"]: p for p in rows(race / "packets.jsonl")}
    turns = {t["frame"]: t for t in rows(race / "turns.jsonl")}
    if proof["mismatching_frames"] or proof["seed"] != 606925 or len(turns) != 599:
        raise ValueError("The current release did not reproduce the reference race")
    cases = (
        ("first-life", 1, 1096, 1108, [("ArrowRight", 1), ("ArrowDown", 3)],
         [("ArrowRight", 2), ("ArrowDown", 2)], [121, 157, 137, 169]),
        ("second-life", 2, 2076, 2087, [("ArrowDown", 1), (None, 1), ("ArrowRight", 2)],
         [("ArrowRight", 2), ("ArrowDown", 1), (None, 1)], [116, 94, 131, 106]),
    )
    result = {}
    for name, life, frame, crash, before, after, orange in cases:
        pictured = proof["approach"][str(frame)]
        turn = turns[frame]
        first_hash = sha256((race / "pictures" / (turn["image_sha256"] + ".jpg")).read_bytes()).hexdigest()
        if (first_hash != pictured["image"] or first_hash != packets[frame]["image"]
                or orange not in pictured["orange"] or pictured["car"] is None):
            raise ValueError("Different pictured approach")
        def keys(spec):
            return [[key] if key else [] for key, count in spec for _ in range(count)]
        def action(spec):
            steps = [{"keys": [key] if key else [], "duration_frames": count} for key, count in spec]
            return ["sequence", {"steps": [*steps, {"keys": [], "duration_frames": 0}]}]
        initial = [turn["tool"],turn["params"]]
        following = packets[frame + 4]
        original_keys = [next((s["keys"] for s in following["program"] if s["start_frame"] <= t < s["end_frame"]), [])
                         for t in range(frame + 4, frame + 8)]
        if initial != action(before) or not following["last_action"]["ok"] or original_keys != keys(before):
            raise ValueError("Original moves or receipt differ")
        result[name] = dict(life=life, frame=frame, crash=crash, image=first_hash, initial=initial,
                            replacement=action(after), original_keys=original_keys, replacement_keys=keys(after),
                            pictured_car=pictured["car"], pictured_obstacle=orange)
    return result


if __name__ == "__main__":
    import json
    print(json.dumps(registered(Path(sys.argv[1])), indent=2))
