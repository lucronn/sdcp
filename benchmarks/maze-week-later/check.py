"""Re-read the three held-out maze pairs, including displayed dates, walls and scores."""
from datetime import date, timedelta
from hashlib import sha256
from itertools import pairwise
import json
from pathlib import Path
import re
import sys

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "maze-next-floor"))
from compare import action, read_game, read_picture
from maze_pixels import number

GRID = range(4, 12000, 4)


def printed_date(path):
    with Image.open(path) as source:
        area = source.crop((source.width // 2, 0, source.width, round(source.height * .04)))
    ink = area.convert("L").point(lambda v: 255 if v >= 100 else 0)
    spans = [m.span() for m in re.finditer(rb"\x01+", bytes(ink.getprojection()[0]))]
    assert len(spans) == 17 and spans[9][0] - spans[8][1] >= spans[9][1] - spans[9][0]
    digits = []
    for lo, hi in spans[-8:]:
        stripe = ink.crop((lo, 0, hi, ink.height))
        digits.append(str(number(stripe, [stripe.getbbox()])))
    year, month, day = "".join(digits[:4]), "".join(digits[4:6]), "".join(digits[6:])
    return date.fromisoformat("-".join((year, month, day))).isoformat()


def game(folder, day, role, protocol):
    ids = json.loads((HERE.parent / ("maze-flower-rescue" if role == "selected" else "maze-july-board-filter")
                      / "identity.json").read_bytes())
    label = "selected" if role == "selected" else "candidate"
    assert ids[label] == protocol[role]
    summary, rows = read_game(folder, day, protocol[role], ids[label + "_agent"])
    job = json.loads((folder / "job.json").read_bytes())
    assert (job["exit"], job["date"], job["role"], job["notebook"]) == (0, day, role, protocol[role])
    assert 0 < job["start_ns"] < job["end_ns"]
    opening = json.loads((folder / "opening.json").read_bytes())
    assert [opening["columns"], opening["rows"], opening["grid_frames"]] == [30, 20, 4]
    frames = opening["frames"]
    assert len(frames) == 2 and frames[1] - frames[0] == 4
    by_frame = {r["frame"]: r for r in rows}
    for frame, digest in zip(frames, opening["images"], strict=True):
        image = folder / "pictures" / (digest + ".jpg")
        assert sha256(image.read_bytes()).hexdigest() == by_frame[frame]["image_sha256"] == digest
        board, hud = read_picture(image)
        assert (hud["floor"], hud["nutrients"]) == (1, 1) and 48 <= hud["battery"] <= 50
        assert "".join("#" if c == "#" else "." for c in board) == opening["walls"]
        assert printed_date(image) == day == opening["pictured_date"]
    best = max(summary["attempts"], key=lambda r: r["peak"])
    return {
        "steps": len(rows), "missing": [f for f in GRID if f not in by_frame],
        "points": summary["peak"], "floor": best["peak_floor"], "food": best["peak_nutrients"],
        "peak_frame": best["peak_frame"], "peak_picture": best["peak_picture"],
        "attempts": len(summary["attempts"]), "attempt_peaks": [a["peak"] for a in summary["attempts"]],
        "clean": summary["clean"], "errors": summary["errors"], "bad_receipts": summary["bad_receipts"],
        "gateway_score": summary["gateway_score"], "raw_score": summary["raw_score"],
    }, by_frame, opening, summary["seed"], job


def compare(a, b):
    prefix = 0
    same_photos = same_actions = common = 0
    first = None
    for frame in GRID:
        old, new = a.get(frame), b.get(frame)
        if old is not None and new is not None:
            common += 1
            same_picture = old["image_sha256"] == new["image_sha256"]
            same_action = action(old) == action(new)
            same_photos += same_picture
            same_actions += same_action
            if first is None and same_picture and same_action:
                prefix += 1
                continue
        if first is None:
            def describe(row):
                return None if row is None else {"picture": row["image_sha256"], "action": action(row)}
            kind = ("missing scheduled observation" if old is None or new is None else
                    "different control on the same picture" if same_picture else "different pictures")
            first = {"frame": frame, "game_seconds": frame / 20, "reason": kind,
                     "selected": describe(old), "trial": describe(new)}
            if old and new and same_picture and old.get("hud") and old.get("hud")==new.get("hud"):
                first["starting_counters"]=old["hud"]
                first["following_counters"]={role:following_counters(turns,frame,old["hud"])
                                             for role,turns in (("selected",a),("trial",b))}
    return {"identical_starting_pictures_and_actions": prefix, "first_difference": first,
            "common_frames": common, "same_pictures": same_photos, "same_actions": same_actions}


def following_counters(turns, start, initial):
    picking=changing=None
    for frame in range(start+4,min(start+404,12000),4):
        row=turns.get(frame)
        hud=row.get("hud") if row else None
        if not hud:
            continue
        current={"frame":frame,"after_s":(frame-start)/20,"picture":row["image_sha256"],**hud}
        if hud["floor"]!=initial["floor"]:
            changing=current
            break
        if picking is None and hud["nutrients"]>initial["nutrients"]:
            picking=current
    return {"first_nutrient_gain_on_starting_floor":picking,"first_different_floor":changing}


def check(day_filter=None):
    spec = json.loads((HERE / "protocol.json").read_bytes())
    pairs, jobs, layouts = [], [], set()
    for entry in spec["dates"]:
        day = entry["date"]
        if day_filter is not None and day != day_filter:
            continue
        assert date.fromisoformat(day) == date.fromisoformat(entry["tuning_date"]) + timedelta(days=7)
        summaries, ledgers = {}, {}
        evidence = {}
        for role in entry["order"]:
            folder = HERE / (day + "-" + role)
            summary, turns, opening, seed, job = game(folder, day, role, spec)
            summaries[role], ledgers[role] = summary, turns
            evidence[role] = (opening["walls"], seed)
            jobs.append(job)
        assert evidence["selected"] == evidence["trial"]
        walls, seed = evidence["trial"]
        digest = sha256(walls.encode()).hexdigest()
        assert digest not in layouts
        layouts.add(digest)
        delta = summaries["trial"]["points"] - summaries["selected"]["points"]
        pairs.append({"date": day, "opening_walls_sha256": digest, "seed": seed, **summaries,
                      "trial_minus_selected": delta, **compare(ledgers["selected"], ledgers["trial"])})
    assert all(a["end_ns"] <= b["start_ns"] for a, b in pairwise(jobs))
    if day_filter is not None:
        if len(pairs)!=1:
            raise ValueError("The requested date is not registered")
        return pairs[0]
    changes = [r["trial_minus_selected"] for r in pairs]
    return {"pairs": pairs, "wins": sum(v > 0 for v in changes), "ties": changes.count(0),
            "losses": sum(v < 0 for v in changes), "consistent_gain": max(changes) > 0 and min(changes) >= 0}


if __name__ == "__main__":
    print(json.dumps(check(*sys.argv[1:]), indent=2))
