"""Find the first changed steering request and each interval with different stripe credit."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from itertools import groupby
import json
import sys


def camera(folder):
    from agent import track_image
    from race_score import read_race_score, read_racing_line

    pictures = {}
    for packet in json.loads((folder / "pictures.json").read_bytes()):
        for seconds, digest in packet["recent"]:
            frame = round(seconds * 20)
            assert pictures.setdefault(frame, digest) == digest
    turns = [json.loads(row) for row in (folder / "turns.jsonl").read_bytes().splitlines()]
    actions = {row["frame"]: [row["tool"], row["params"]] for row in turns}
    assert sorted(actions) == list(range(4, 12000, 4))
    assert sorted(pictures) == list(range(1, 11997))
    readings = {}
    for tick, key in pictures.items():
        image = (folder / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(image).hexdigest() == key
        board = track_image(image)
        screen, points = read_race_score(board)
        stripe = read_racing_line(board) if screen == "racing" else None
        readings[tick] = stripe or screen, points
    return actions, pictures, readings


def compare(left, right):
    old, new = left[2], right[2]
    credit = {f: int(new[f][0] == "green") - int(old[f][0] == "green") for f in old}
    intervals = []
    net = 0
    for change, ticks in groupby(credit, key=credit.get):
        frames = list(ticks)
        if change:
            net += change * len(frames)
            intervals.append({"first": frames[0], "last": frames[-1], "change": change * len(frames), "net": net})
    altered = [f for f in left[0] if left[0][f] != right[0][f]]
    first = altered[0]
    assert left[1][first] == right[1][first]
    return {
        "first_changed_command": first, "picture_at_change": left[1][first],
        "first_different_picture": next(f for f in left[1] if left[1][f] != right[1][f]),
        "commands": [left[0][first], right[0][first]], "different_decisions": len(altered),
        "stripe_frames": [dict(Counter(v[0] for v in items.values())) for items in (old, new)],
        "difference_in_green_frames": net, "intervals": intervals,
        "last_picture_scores": [old[11996][1], new[11996][1]],
    }


if __name__ == "__main__":
    root, source, kit = [Path(p).resolve() for p in sys.argv[1:]]
    sys.path[:0] = [str(source), str(kit)]
    print(json.dumps(compare(*(camera(root / role / "off_line") for role in ("selected", "trial"))), indent=2))
