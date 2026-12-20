"""Align the two first lives on entry to floor 14 and compare every subsequent turn."""
from hashlib import sha256
from itertools import takewhile
import json
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
GAME = run_path(str(HERE / "verify.py"))


def compare():
    starts, ends, ledgers, life_pictures = [], [], [], []
    for label, number in (("two", 2), ("three", 3)):
        files = GAME["BASE"]["load_archive"](HERE / (label + ".tar.xz"))
        identity = json.loads((HERE / f"{number}-id.json").read_bytes())["candidate"]
        checked, run, rows = GAME["summary"](files, identity)
        life = checked["first_life"]
        starts.append(life["entry_floor_14"]["frame"])
        ends.append(life["depletion"]["frame"])
        ledgers.append(rows)
        life_pictures.append({point: files[run["maze_attempts"][0][point]["image"]]
                              for point in ("peak", "depletion")})
    span = min(end - start for start, end in zip(starts, ends, strict=True))
    checks = []
    for offset in range(0, span + 1, 4):
        a, b = (rows.get(start + offset) for rows, start in zip(ledgers, starts, strict=True))
        if a is None or b is None:
            checks.append((False, False))
        else:
            checks.append(((a["tool"], a["params"]) == (b["tool"], b["params"]),
                           a["image_sha256"] == b["image_sha256"]))
    suffix = sum(1 for _ in takewhile(all, reversed(checks)))
    first = len(checks) - suffix
    first_frames = [s + 4 * first for s in starts] if suffix else []
    at_match = [r[f]["hud"] for f, r in zip(first_frames, ledgers)] if suffix else []
    pictures = {point: dict(equal=life_pictures[0][point] == life_pictures[1][point],
                            digests=[sha256(p[point]).hexdigest() for p in life_pictures])
                for point in ("peak", "depletion")}
    assert (HERE / "floor-52.jpg").read_bytes() == life_pictures[0]["peak"] == life_pictures[1]["peak"]
    return dict(floor_14_frames=starts, depletion_frames=ends, frame_offset=starts[1] - starts[0],
                scheduled=len(checks), matching_choices=sum(choice for choice, _ in checks),
                matching_pictures=sum(picture for _, picture in checks),
                consecutive_matching_pictures_and_choices_at_end=suffix,
                matching_suffix_start_frames=first_frames, first_matching_hud=at_match,
                first_life_pictures=pictures)


if __name__ == "__main__":
    print(json.dumps(compare(), indent=2))
