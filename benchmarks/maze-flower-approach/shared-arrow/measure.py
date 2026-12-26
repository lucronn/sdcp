"""Verify the six clocks and locate the first different action on each daily maze."""

import argparse
import gzip
import json
import shutil
import sys
from hashlib import sha256
from pathlib import Path

from play import CASES, HERE


def picture(folder, frame):
    sub = "opening" if frame <= 240 else "later"
    return folder / sub / f"{frame:05d}.jpg"


def action(row):
    return row["tool"], row["params"]


def archive(folder, dest):
    dest.mkdir(parents=True, exist_ok=True)
    receipt = json.loads((folder / "practice.json").read_bytes())
    (dest / "turns.jsonl.gz").write_bytes(gzip.compress((folder / "turns.jsonl").read_bytes(), mtime=0))
    shutil.copyfile(folder / "practice.json", dest / "practice.json")
    peak = receipt["practice_score"]["picture"]
    dates = [picture(folder, frame) for frame in receipt["opening_layout"]["frames"]]
    for source in [folder / peak["image"], picture(folder, 4), *dates]:
        raw = source.read_bytes()
        (dest / (sha256(raw).hexdigest() + ".jpg")).write_bytes(raw)


def audit(folder, case, book, pictured_hud):
    from practice_notebook import pictured_daily_date

    receipt = json.loads((folder / "practice.json").read_bytes())
    rows = list(map(json.loads, gzip.decompress((folder / "turns.jsonl.gz").read_bytes()).splitlines()))
    day, seconds = CASES[case]
    layout = receipt["opening_layout"]
    assert len(layout["images"]) == 2 and layout["pictured_date"] == day
    for frame, digest in zip(layout["frames"], layout["images"], strict=True):
        raw = (folder / (digest + ".jpg")).read_bytes()
        assert sha256(raw).hexdigest() == digest == rows[frame // 4 - 1]["image_sha256"]
        assert pictured_daily_date(raw) == day
    assert receipt["notebook_sha256"] == book and receipt["practice_date"] == day
    assert receipt["game"] == "blarglike" and receipt["game_s"] == seconds
    assert [r["frame"] for r in rows] == list(range(4, seconds * 20, 4))
    assert receipt["steps"] == len(rows) and receipt["decision_grid"]["unobserved_points"] == 0
    assert receipt["agent_errors"] == receipt["refused"] == receipt["dropped"] == 0
    for r in rows[1:]:
        prev = r["previous"]
        assert prev["ok"] and not any(prev.get(k) for k in ("dropped", "replaced", "error", "notice"))
    peak = receipt["practice_score"]["picture"]
    peak_row = next(r for r in rows if r["frame"] == peak["frame"])
    for row in [rows[0], peak_row]:
        raw = (folder / (row["image_sha256"] + ".jpg")).read_bytes()
        assert sha256(raw).hexdigest() == row["image_sha256"]
    hud = pictured_hud(raw)
    assert hud and all(hud[k] == peak[k] for k in ("floor", "nutrients", "battery", "score"))
    assert peak["sha256"] == peak_row["image_sha256"] and peak_row["hud"] == hud
    assert max(r["hud"]["score"] for r in rows if r.get("hud")) == hud["score"]
    return rows, {
        "peak": hud["score"],
        "peak_s": peak["seconds"],
        "peak_jpeg": peak["sha256"] + ".jpg",
        "turns": len(rows),
        "errors": receipt["agent_errors"],
        "dropped": receipt["dropped"],
        "arrows": sum(r["params"].get("key", "").startswith("Arrow") for r in rows),
        "seed": receipt["seed"],
        "gateway_score": receipt["gateway_row"]["score"],
    }


def window(run, case, start, rows, source):
    result = {}
    for who in ("parent", "trial"):
        name = case + "-" + who
        folder = HERE / "records" / name
        pictures = []
        for row in rows[who][start - 1 : start + 4]:
            frame = row["frame"]
            digest = row["image_sha256"]
            path = folder / (digest + ".jpg")
            if source:
                shutil.copyfile(picture(run / name, frame), path)
            raw = path.read_bytes()
            assert sha256(raw).hexdigest() == digest
            from agent import dungeon_scene
            from dungeon_movement import pictured_hud

            cells, _ = dungeon_scene(raw)
            hud = pictured_hud(raw)
            assert hud == row["hud"] and cells.count("@") == 1
            assert cells.index("@") == row["maze_tiles"].index("@")
            pictures.append(
                {
                    "frame": frame,
                    "key": row["params"].get("key"),
                    "tool": row["tool"],
                    "player": cells.index("@"),
                    "hud": hud,
                    "jpeg": path.name,
                }
            )
        result[who] = pictures
    return result


def earlier_arrival(evidence):
    old, new = evidence["parent"], evidence["trial"]
    if len(old) != 5 or len(new) != 5:
        return None
    matching_start = all(old[i]["jpeg"] == new[i]["jpeg"] for i in (0, 1))
    if not (
        matching_start
        and new[0]["key"] == old[0]["key"]
        and old[1]["tool"] == "skip"
        and new[1]["key"]
        and new[1]["key"] == old[2]["key"]
    ):
        return None

    def state(row):
        return row["player"], row["hud"]

    if (
        state(old[2]) != state(new[2])
        or state(old[4]) != state(new[3])
        or state(old[3]) == state(new[3])
    ):
        return None
    return {
        "key": new[1]["key"],
        "trial_key_frame": new[1]["frame"],
        "parent_key_frame": old[2]["frame"],
        "trial_arrival_frame": new[3]["frame"],
        "parent_arrival_frame": old[4]["frame"],
        "earlier_s": (old[4]["frame"] - new[3]["frame"]) / 20,
    }


def observed_lead(parent, trial):
    """Compare each notebook's best pictured score so far, on the same decision clock."""
    total = {"ahead": 0, "tied": 0, "behind": 0}
    previous = candidate = 0
    for left, right in zip(parent, trial, strict=True):
        if left.get("hud"):
            previous = max(previous, left["hud"]["score"])
        if right.get("hud"):
            candidate = max(candidate, right["hud"]["score"])
        if previous and candidate:
            label = "ahead" if candidate > previous else "behind" if candidate < previous else "tied"
            total[label] += 1
    return total


def finish_photos(case, rows, run, source, pictured_hud):
    from agent import dungeon_scene

    photos = {}
    for who, turns in rows.items():
        name = f"{case}-{who}"
        photos[who] = []
        for row in turns[-5:]:
            path = HERE / "records" / name / (row["image_sha256"] + ".jpg")
            if source:
                shutil.copyfile(picture(run / name, row["frame"]), path)
            raw = path.read_bytes()
            assert sha256(raw).hexdigest() == row["image_sha256"]
            hud = pictured_hud(raw)
            board, _ = dungeon_scene(raw)
            assert (
                board.count("@") == 1
                and hud == row["hud"]
                and hud["score"] == hud["floor"] * hud["nutrients"]
            )
            photos[who].append(
                {"frame": row["frame"], "player": board.index("@"), "hud": hud, "jpeg": path.name}
            )
    return photos


def compare(run, case, pins, pictured_hud, source):
    rows, results = {}, {}
    for who in ("parent", "trial"):
        name = case + "-" + who
        dest = HERE / "records" / name
        if source:
            archive(run / name, dest)
        rows[who], results[who] = audit(dest, case, pins[who], pictured_hud)
    a, b = rows["parent"], rows["trial"]
    assert results["parent"]["seed"] == results["trial"]["seed"]

    def first_board(turns):
        return next(r for r in turns if r.get("maze_tiles") and "@" in r["maze_tiles"])

    x, y = first_board(a), first_board(b)
    assert (x["frame"], x["image_sha256"], x["maze_tiles"]) == (
        y["frame"],
        y["image_sha256"],
        y["maze_tiles"],
    )
    fork = next((i for i, (x, y) in enumerate(zip(a, b, strict=True)) if action(x) != action(y)), None)
    common_peak = min(results["parent"]["peak"], results["trial"]["peak"])
    pictures = None if fork is None else window(run, case, fork, rows, source)
    return {
        "players": results,
        "first_matching_board": x["frame"],
        "common_score": common_peak,
        "identical_peak_picture": results["parent"]["peak_jpeg"] == results["trial"]["peak_jpeg"],
        "observed_peak_by_decision": observed_lead(a, b),
        "first_at_least_common_s": {
            who: next(r["seconds"] for r in rr if r.get("hud") and r["hud"]["score"] >= common_peak)
            for who, rr in rows.items()
        },
        "first_difference_frame": None if fork is None else b[fork]["frame"],
        "identical_picture_at_fork": None
        if fork is None
        else a[fork]["image_sha256"] == b[fork]["image_sha256"],
        "earlier_arrival": earlier_arrival(pictures) if pictures else None,
        "window": pictures,
        "last_five_pictures": finish_photos(case, rows, run, source, pictured_hud)
        if case == "october"
        else None,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("installed", type=Path, help="Frozen trial participant with picture readers")
    parser.add_argument("--import-runs", type=Path)
    args = parser.parse_args()
    sys.path.insert(0, str(args.installed.resolve()))
    from dungeon_movement import pictured_hud

    pins = {
        "parent": json.loads((HERE / "release.json").read_bytes())["notebook"],
        "trial": json.loads((HERE / "builds.json").read_bytes())["trial"]["notebook"],
    }
    result = {
        case: compare(args.import_runs, case, pins, pictured_hud, args.import_runs is not None)
        for case in CASES
    }
    path = HERE / "results.json"
    fresh_delta = {
        case: result[case]["players"]["trial"]["peak"] - result[case]["players"]["parent"]["peak"]
        for case in ("april", "october")
    }
    acceptance = {
        "earlier_verified_arrival": any(
            pair["earlier_arrival"] and pair["earlier_arrival"]["earlier_s"] >= 0.2
            for pair in result.values()
        ),
        "fresh_peak_changes": fresh_delta,
        "higher_peak_gate": max(fresh_delta.values()) > 0 and min(fresh_delta.values()) >= 0,
    }
    gate = HERE / "acceptance.json"
    if args.import_runs:
        path.write_text(json.dumps(result, indent=2) + "\n")
        gate.write_text(json.dumps(acceptance, indent=2) + "\n")
    else:
        assert json.loads(path.read_bytes()) == result
        assert json.loads(gate.read_bytes()) == acceptance
    for case, pair in result.items():
        print(
            case,
            {k: (v["peak"], v["peak_s"], v["turns"]) for k, v in pair["players"].items()},
            "first different frame",
            pair["first_difference_frame"],
        )
