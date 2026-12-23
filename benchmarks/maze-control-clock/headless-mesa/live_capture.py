"""Compare the direct score recording with the first minute of the independent full game."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile

from camera import score_panel
from strips import read_strips


def read_log(archive):
    with archive.open("turns.jsonl") as log:
        return [json.loads(line) for line in log]


def control(row):
    previous = {k: v for k, v in row["previous"].items() if k != "wall_latency_s"}
    return [row["frame"], row["tool"], row["params"], previous]


def first_difference(expected, actual, key):
    for before, after in zip(expected, actual):
        if key(before) != key(after):
            return {"frame": after["frame"], "full_camera": key(before), "direct": key(after)}
    if len(actual) != len(expected):
        return {"expected_rows": len(expected), "actual_rows": len(actual)}
    return None


def measure(source, direct, reference, *, originals=None):
    with ZipFile(direct) as short, ZipFile(reference) as full:
        rows = read_log(short)
        baseline = [row for row in read_log(full) if row["frame"] < 1200]
        index = json.loads(short.read("strip-index.json"))
        prior = json.loads(full.read("strip-index.json"))
        practice = json.loads(short.read("practice.json"))
        game, = json.loads(short.read("gga_run_details.json"))["per_game_results"]
        common = index.keys() & prior.keys()
        different_strips = sum(index[key] != prior[key] for key in common)
        sizes = {row["image_sha256"]: row["image_bytes"] for row in rows}
        if index.keys() != sizes.keys():
            raise ValueError("The direct archive and decision camera hashes differ")
        if originals is not None:
            for key in common:
                jpeg = (originals / (key + ".jpg")).read_bytes()
                if (sha256(jpeg).hexdigest() != key or len(jpeg) != sizes[key] or
                        sha256(score_panel(jpeg).tobytes()).hexdigest() != index[key]):
                    raise ValueError(f"Original decision JPEG differs for {key}")
        full_practice = json.loads(full.read("practice.json"))
        identity = all(practice[key] == full_practice[key] for key in
                       ("seed", "game", "notebook_sha256", "source_sha256"))

    score = read_strips(source, direct, None)
    prior_scores = read_strips(source, reference, None)
    prefix = [item for item in prior_scores["improvements"] if item["confirmed_frame"] < 1200]
    pictures = first_difference(baseline, rows, lambda row: [row["frame"], row["image_sha256"]])
    controls = first_difference(baseline, rows, control)
    commands = sum(control(a)[:3] != control(b)[:3] for a, b in zip(baseline, rows))
    delivery_frames = [b["previous"]["run_frame"] - a["previous"]["run_frame"]
                       for a, b in zip(baseline, rows)
                       if "run_frame" in a["previous"] and "run_frame" in b["previous"]]
    cadence = game["cadence_stats"]
    clean = (game["status"] == "ok" and not game.get("agent_error") and
             practice["refused"] == practice["dropped"] == practice["agent_errors"] ==
             cadence["refused"] == cadence["replaced"] == cadence["dropped"] == game["action_errors"] == 0)
    size = sum(sizes.values())
    archive_bytes = direct.stat().st_size
    covered = [r["frame"] for r in rows] == list(range(4, 1200, 4))
    passes = (identity and practice["seed"] == 1899057164 and practice["game_s"] == 60 and
              covered and cadence["replies"] == 299 and clean and pictures is None and controls is None
              and different_strips == 0 and score["different_from_live_reader"] == 0
              and score["improvements"] == prefix and archive_bytes * 10 < size)
    return {
        "same_release_game_and_seed": identity, "game_seconds": practice["game_s"], "seed": practice["seed"],
        "decisions": len(rows), "complete_decision_grid": covered, "accepted_replies": cadence["replies"],
        "clean_inputs": clean, "first_different_picture": pictures, "first_different_control": controls,
        "different_commands_on_common_decisions": commands,
        "different_applied_frames": sum(delta != 0 for delta in delivery_frames),
        "max_absolute_applied_frame_difference": max(map(abs, delivery_frames), default=0),
        "distinct_decision_jpegs": len(index), "jpegs_in_common": len(common),
        "different_common_strips": different_strips, "same_score_changes": score["improvements"] == prefix,
        "best_confirmed": score["best_at"]["full"]["highest_confirmed"],
        "distinct_jpeg_bytes": size, "zip_bytes": archive_bytes, "registered_receipt_checks_passed": passes,
    }


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("direct", type=Path)
    cli.add_argument("reference", type=Path)
    cli.add_argument("--originals", type=Path, help="Also check the original full JPEG pixels and lengths")
    args = cli.parse_args()
    print(json.dumps(measure(args.source.resolve(), args.direct, args.reference, originals=args.originals), indent=2))
