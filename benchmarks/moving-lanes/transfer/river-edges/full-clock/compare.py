"""Compare the full March organizer recording with its registered 90-second reference."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image
import polars as pl

study = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(study / "river-edges"), str(study / "multiple-frogs"), str(study)]
from occupied import changes
from bridge_review import review
from score import bay_bounds


def read(directory, name):
    return json.loads((directory / name).read_bytes())


def records(directory):
    packets = read(directory, "pictures.json")
    turns = [json.loads(line) for line in (directory / "turns.jsonl").read_bytes().splitlines()]
    pictures = {}
    controls = {}
    acknowledgments = []
    for i, (turn, packet) in enumerate(zip(turns, packets, strict=True)):
        frame = turn["frame"]
        assert frame not in controls and frame == packet["frame"]
        assert turn["image_sha256"] == packet["image"]
        controls[frame] = [turn["tool"], turn["params"]]
        for sec, key in packet["recent"]:
            tick = round(sec * 20)
            assert tick not in pictures
            pictures[tick] = key
        assert pictures[frame] == packet["image"]
        if i:
            ack = turn["previous"]
            acknowledgments.append(ack.get("ok") is True and ack.get("tool") == turns[i - 1]["tool"])
    return pictures, controls, acknowledgments


def shared(earlier, later):
    common = sorted(earlier.keys() & later.keys())
    changed = [frame for frame in common if earlier[frame] != later[frame]]
    return {"reference": len(earlier), "shared": len(common), "matched": len(common) - len(changed),
            "first_changed": changed[0] if changed else None,
            "missing": sorted(earlier.keys() - later.keys())}


def letters(jpeg):
    with Image.open(jpeg) as image:
        return (np.asarray(image.crop((344, 11, 523, 45)).convert("RGB")) > 225).all(axis=2)


def compare(short, full, *, expected_seconds=600, reference_seconds=90,
            notebook="9befac134ffb5cf658265b05e233ef5590b886810c30110ee5ca27d234789828",
            reference_notebook="9befac134ffb5cf658265b05e233ef5590b886810c30110ee5ca27d234789828",
            course=("2027-03-11", "independent-bridge-mar11")):
    earlier = read(short, "practice.json")
    run = read(full, "practice.json")
    for key in ("seed", "practice_date", "practice_seed_salt"):
        assert earlier[key] == run[key]
    assert earlier["notebook_sha256"] == reference_notebook
    assert run["notebook_sha256"] == notebook
    assert run["minutes"] * 60 == expected_seconds and earlier["game_s"] == reference_seconds
    assert (run["practice_date"], run["practice_seed_salt"]) == course
    (game,) = read(full, "gga_run_details.json")["per_game_results"]
    assert game["seed"] == run["seed"]
    old_pictures, old_moves, _ = records(short)
    pictures, moves, receipts = records(full)
    scheduled = set(range(4, 20 * expected_seconds, 4))
    assert moves.keys() <= scheduled
    assert game["steps"] == run["steps"] == len(moves)
    parquet = pl.read_parquet(full / "submission.parquet").to_dicts()
    assert parquet == [run["gateway_row"]]
    changes_seen = changes(full)  # Also verifies the digest of every delivered picture.
    original = full / "pictures"
    bounds = bay_bounds((original / (pictures[min(pictures)] + ".jpg")).read_bytes())
    observed = review(full, follow_respawns=True)
    landings = []
    for item in observed["crossings"]:
        route = item["trajectory"]
        (bay,) = [i for i, (left, right) in enumerate(bounds, 1) if left <= route[-1]["x"] < right]
        landings.append({"bay": bay, "landing_seconds": item["landing"], "confirmed_seconds": item["confirmed"],
                         "start_frame": route[0]["frame"], "finish_frame": route[-1]["frame"],
                         "continuous_frames": len(route), "finish_jpeg": route[-1]["jpeg"]})
    template = letters(study / "multiple-frogs/fresh-game-over.jpg")
    banners = []
    previous = None
    counts = Counter()
    for frame, digest in sorted(pictures.items()):
        glyphs = letters(original / (digest + ".jpg"))
        kind = "no banner"
        if glyphs.sum() > 250:
            overlap = int((glyphs & template).sum()) / int((glyphs | template).sum())
            kind = "Game Over" if overlap >= 0.90 else "other lettering"
        counts[kind] += 1
        if kind != previous:
            banners.append({"frame": frame, "seconds": frame / 20, "kind": kind, "jpeg": digest})
        previous = kind
    return {"notebook": run["notebook_sha256"], "seed": run["seed"], "game_seconds": run["game_s"],
            f"first_{reference_seconds}_seconds": {"controls": shared(old_moves, moves), "pictures": shared(old_pictures, pictures)},
            "scheduled": len(scheduled), "received": len(moves), "missing": sorted(scheduled - moves.keys()),
            "drawn": game["picture_stats"]["drawn"], "delivered": len(pictures),
            "acknowledged": sum(receipts), "expected_acknowledgments": len(receipts),
            "refused": run["refused"], "dropped": run["dropped"], "callback_errors": run["agent_errors"],
            "action_errors": game["action_errors"], "organizer_status": game["status"], "raw_score": game["score"],
            "submission": parquet, "continuous_arrivals_before_first_banner": landings,
            "observed_bay_changes": changes_seen, "banner_transitions": banners, "banner_frames": counts,
            "final_picture": {"frame": max(pictures), "jpeg": pictures[max(pictures)]}}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("short", type=Path)
    cli.add_argument("full", type=Path)
    cli.add_argument("--check", type=Path)
    args = cli.parse_args()
    measured = compare(args.short, args.full)
    if args.check:
        assert measured == json.loads(args.check.read_bytes())
        print("The original games reproduce the contacts, pictures, bays and terminal screen.")
    else:
        print(json.dumps(measured, indent=2))
