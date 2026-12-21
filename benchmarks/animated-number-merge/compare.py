"""Compare two finished games, with a separate check of the original stuck pictures."""

import argparse
import gzip
import itertools
import json
from hashlib import sha256
from pathlib import Path

from benchmark import IDS, RECOVERY_ID
from check import confirmed

HERE = Path(__file__).resolve().parent


def game(folder, identity, seconds=360):
    record = json.loads((folder / "gateway.json").read_bytes())
    visual = json.loads((folder / "finish.json").read_bytes())
    with gzip.open(folder / "boards.jsonl.gz", "rb") as stream:
        rows = [json.loads(line) for line in stream]
    assert record["notebook"] == identity and record["steps"] == len(rows)
    end = (folder / "finish.jpg").read_bytes()
    assert sha256(end).hexdigest() == rows[-1]["image_sha256"]
    keys = [r for r in rows if r["tool"] == "press_key"]
    deliveries = sum(
        left["tool"] == "press_key"
        and confirmed(right["previous"], "press_key", right["frame"])
        for left, right in itertools.pairwise(rows)
    )
    return rows, {
        "seed": record["seed"],
        "score": visual["score"],
        "won": visual["win_banner"],
        "largest_tile_on_final_screen": max(visual["visible_tiles"])
        if visual.get("visible_tiles")
        else visual.get("largest_visible_tile"),
        "arrows": len(keys),
        "confirmed_arrows": deliveries,
        "last_arrow_frame": keys[-1]["frame"] if keys else None,
        "decisions": len(rows),
        "game_seconds": record["seconds"],
        "raw_score": record["raw_score"],
        "complete": (
            [r["frame"] for r in rows] == list(range(4, round(20 * seconds), 4))
            and record["seconds"] == seconds
            and record["wall_capped_s"] is None
        ),
        "clean_controls": (
            not record["action_errors"]
            and not any(
                record["cadence"].get(field, 0)
                for field in ("refused", "dropped", "replaced", "relaunches", "reloads")
            )
            and all(
                confirmed(b["previous"], a["tool"], b["frame"])
                for a, b in itertools.pairwise(rows)
            )
            and not any(r.get("agent_error") for r in rows)
        ),
    }


def report():
    installed, control = game(HERE, IDS["installed"])
    recovered, trial = game(HERE / "recovery", RECOVERY_ID)
    assert (
        control["seed"] == trial["seed"]
        and installed[0]["image_sha256"] == recovered[0]["image_sha256"]
    )
    by_frame = {r["frame"]: r for r in installed}
    other = {r["frame"]: r for r in recovered}
    common = sorted(by_frame.keys() & other.keys())
    first_difference = next(
        (
            f
            for f in common
            if by_frame[f]["image_sha256"] != other[f]["image_sha256"]
            or by_frame[f]["params"] != other[f]["params"]
            or by_frame[f]["tool"] != other[f]["tool"]
        ),
        None,
    )
    stuck = json.loads((HERE / "finish.json").read_bytes())
    unchanged = [
        r for r in installed if r["frame"] >= stuck["unbroken_final_picture_from_frame"]
    ]
    assert len(unchanged) == stuck["identical_final_pictures"]
    assert all(r["image_sha256"] == installed[-1]["image_sha256"] for r in unchanged)
    for path in (HERE / "stall-pictures").glob("*.jpg"):
        assert (
            sha256(path.read_bytes()).hexdigest()
            == by_frame[int(path.stem)]["image_sha256"]
        )
    later_arrows = [
        r
        for r in recovered
        if r["frame"] > control["last_arrow_frame"] and r["tool"] == "press_key"
    ]
    last_motion = later_arrows[-1]["frame"] if later_arrows else 2400
    later_start = max(2400, min(last_motion - 60, common[-1] - 100))
    return {
        "installed": control,
        "recovery": trial,
        "same_opening": installed[0]["image_sha256"],
        "first_difference_frame": first_difference,
        "first_difference_has_same_picture": (
            by_frame[first_difference]["image_sha256"]
            == other[first_difference]["image_sha256"]
        )
        if first_difference
        else None,
        "recovery_arrows_after_old_stop": len(later_arrows),
        "last_shared_frame": common[-1],
        "film_later_start": later_start,
        "qualifies_for_independent_game": (
            trial["complete"]
            and trial["clean_controls"]
            and trial["score"] > control["score"]
            and trial["confirmed_arrows"] > control["confirmed_arrows"]
        ),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    outcome = report()
    if args.check:
        assert outcome == json.loads((HERE / "comparison.json").read_bytes())
    print(json.dumps(outcome, indent=2))
