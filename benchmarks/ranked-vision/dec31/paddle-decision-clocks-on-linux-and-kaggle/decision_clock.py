"""Account for unobserved SDK decision slots using the gateway's receipt frame."""

import argparse
from collections import Counter, defaultdict
from hashlib import file_digest, sha256
import json
from math import isclose, isfinite
from pathlib import Path
import tarfile


def classify(reply):
    meta = reply.get("meta") or {}
    if meta.get("court_stroke") is True:
        return "recovered_stroke" if meta.get("rail_recovery") is True else "court_stroke"
    if "written_opening" in meta:
        return "written_opening"
    return "skip" if reply["tool"] == "skip" else "other_active"


def measure(turns, seconds, fps, grid):
    if (type(fps) is not int or type(grid) is not int or fps <= 0 or grid <= 0
            or not isfinite(seconds) or seconds <= 0):
        raise ValueError("Invalid game clock")
    last = round(seconds * fps)
    if last < grid or not isclose(last, seconds * fps, rel_tol=0, abs_tol=1e-8):
        raise ValueError("The game duration must end on a valid organizer frame")
    first, stop = grid, last
    frames = [row["frame"] for row in turns]
    if (not frames or any(type(f) is not int or f < first or f >= stop or f % grid for f in frames)
            or any(a >= b for a, b in zip(frames, frames[1:]))):
        raise ValueError("The trace has missing, duplicated or off-grid callback identities")
    if any(not isfinite(r["elapsed_s"]) or not isclose(r["elapsed_s"], r["frame"] / fps, abs_tol=1e-6)
           for r in turns):
        raise ValueError("The callback clocks disagree with the registered frame rate")

    gaps = Counter(before_first_callback=len(range(first, frames[0], grid)),
                   after_last_callback=len(range(frames[-1] + grid, stop, grid)))
    groups = defaultdict(Counter)
    replies = Counter(classify(row["reply"]) for row in turns)
    confirmed = timed = 0
    for turn, following in zip(turns, turns[1:]):
        issued, next_frame = turn["frame"], following["frame"]
        missed = range(issued + grid, next_frame, grid)
        receipt = following.get("previous") or {}
        arrival = receipt.get("received_frame")
        if (receipt.get("ok") is not True or receipt.get("tool") != turn["reply"]["tool"]
                or receipt.get("frame") != next_frame or any(receipt.get(k) for k in ("notice", "error", "dropped"))):
            gaps["without_matched_receipt"] += len(missed)
            continue
        confirmed += 1
        if type(arrival) is not int or not issued <= arrival <= next_frame:
            gaps["without_arrival_clock"] += len(missed)
            continue
        timed += 1
        # At an identical frame the trace does not reveal the order of grid polling and arrival.
        counts = Counter("before_reply_arrived" if f < arrival else
                         "at_arrival_frame" if f == arrival else "after_reply_arrived" for f in missed)
        gaps.update(counts)
        groups[classify(turn["reply"])].update(counts)
    expected = len(range(first, stop, grid))
    if sum(gaps.values()) + len(turns) != expected:
        raise ValueError("The gap categories do not reconcile with the decision clock")
    categories = ("before_first_callback", "before_reply_arrived", "at_arrival_frame", "after_reply_arrived",
                  "without_matched_receipt", "without_arrival_clock", "after_last_callback")
    return dict(expected_slots=expected, callbacks=len(turns), matched_followups=confirmed, timed_followups=timed,
                missed_slots=expected - len(turns), missing_by_clock={key: gaps[key] for key in categories},
                replies=dict(sorted(replies.items())), missing_by_preceding_reply={
                    k: dict(sorted(v.items())) for k, v in sorted(groups.items()) if sum(v.values())})


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def audit(payload, folder):
    registration = payload / "registration.json"
    plan = json.loads(registration.read_bytes())
    report = json.loads((folder / "clue-results.json").read_bytes())
    archive = folder / "clue-games.tar.gz"
    if report["registration"] != digest(registration) or report["archive_sha256"] != digest(archive):
        raise ValueError("Archive or registration differs from the renderer report")
    rows = {}
    with tarfile.open(archive, "r:gz") as pack:
        for record in report["rows"]:
            condition, arm = record["condition"], record["arm"]
            if condition not in plan["schedules"] or arm not in plan["players"] or arm in rows.get(condition, {}):
                raise ValueError("Unexpected or duplicate registered game")
            path = payload / condition / "schedule.json"
            if digest(path) != plan["schedules"][condition]:
                raise ValueError("Changed game schedule")
            case = json.loads(path.read_bytes())
            if (not record["complete"] or record["seed"] != case["games"][plan["game"]]["seed"]
                    or plan["game"] != record["game"] or record["source"] != plan["players"][arm]["ranked"]
                    or record["game_s"] != case["seconds"]):
                raise ValueError("Seed, game duration or participant differs from the registered episode")
            raw = pack.extractfile(f"{condition}/{arm}/turns.jsonl").read()
            if sha256(raw).hexdigest() != record["files"]["turns.jsonl"]:
                raise ValueError("Camera reply trace differs from the scored game")
            result = measure([json.loads(line) for line in raw.splitlines()], case["seconds"],
                             plan["clock"]["fps"], plan["clock"]["grid_frames"])
            if (result["callbacks"] != record["decisions"] or result["missed_slots"] != record["missed_slots"]
                    or result["matched_followups"] != record["acknowledged"]):
                raise ValueError("The independently reconstructed decision grid differs from the organizer")
            rows.setdefault(condition, {})[arm] = dict(seed=record["seed"], player=record["source"],
                trace=record["files"]["turns.jsonl"], raw_score=record["raw"], **result)
    if set(rows) != set(plan["schedules"]) or any(set(r) != set(plan["players"]) for r in rows.values()):
        raise ValueError("The clock audit requires every registered arm")
    return dict(registration=digest(registration), source_report=digest(folder / "clue-results.json"),
                archive=report["archive_sha256"], host=report["host"], games=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("payload", type=Path)
    parser.add_argument("results", type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.payload, args.results), indent=2, allow_nan=False))
