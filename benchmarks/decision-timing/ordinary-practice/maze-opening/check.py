"""Reopen the paired cameras and reproduce the notebook's four reply intervals."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import shutil
from statistics import median
import sys
from tempfile import TemporaryDirectory

from record import DATES, EARLY_DATES, HERE, MAZE, read
sys.path.insert(0, str(MAZE))
from pack_pair import digest, zstd_members


def read_turns(path):
    with path.open() as source:
        return [json.loads(row) for row in source]


def replay_clock(folder, receipt, notebook):
    from practice_timing import reconcile_calls

    ready = read(folder / "camera-clock.json")
    metadata = ready["profile_clock"]
    if ready["notebook_sha256"] != notebook or not metadata["implementation"]:
        raise ValueError("Unknown participant or clock domain")
    with TemporaryDirectory() as directory:
        target = Path(directory)
        shutil.copyfile(folder / "turns.jsonl", target / "turns.jsonl")
        with (folder / "notebook/agent-timings.jsonl").open() as events:
            recovered = reconcile_calls(events, target, expected_session=metadata["session"])
        joined = target / "decision-timings.jsonl"
        if recovered != receipt["decision_timing"] or joined.read_bytes() != (folder / joined.name).read_bytes():
            raise ValueError("Published clocks differ from the two original journals")
        return read_turns(joined)


def measure(folder, day, notebook, timed):
    turns = read_turns(folder / "turns.jsonl")
    practice = read(folder / "practice.json")
    native, = read(folder / "gga_run_details.json")["per_game_results"]
    if (practice["notebook_sha256"] != notebook or practice["practice_date"] != day
            or practice["steps"] != len(turns) or native["steps"] != len(turns)):
        raise ValueError("Unexpected native clock, notebook or practice date")
    frames = [row["frame"] for row in turns]
    expected = set(range(4, 240, 4))
    if (frames != sorted(set(frames)) or not set(frames) <= expected or not frames
            or any(row["seconds"] != row["frame"] / 20 or row["grid_frames"] != 4 or row["fps"] != 20 for row in turns)):
        raise ValueError("Unexpected organizer frame or packet clock")
    for key in {r["image_sha256"] for r in turns}:
        picture = folder / "decision-pictures" / (key + ".jpg")
        if sha256(picture.read_bytes()).hexdigest() != key:
            raise ValueError("Damaged decision picture")
    clocks = []
    if timed:
        clocks = replay_clock(folder, practice, notebook)
    elif "decision_timing" in practice or (folder / "camera-clock.json").exists():
        raise ValueError("Ordinary control contains timing instrumentation")

    def point(i):
        t = turns[i]
        sample = {"frame": t["frame"], "game_seconds": t["seconds"], "round_trip_ms": t["relay_ms"],
                  "action": [t["tool"], t["params"]], "picture": t["image_sha256"],
                  "next_frame": turns[i+1]["frame"] if i+1 < len(turns) else None,
                  "next_input_receipt": turns[i+1]["previous"] if i+1 < len(turns) else None}
        if timed:
            row = clocks[i]
            sample["intervals_ns"] = row["intervals"]
            sample["participant_thread_cpu_ns"] = row["agent_thread_cpu_ns"]
            if not row["ok"] or row["frame"] != t["frame"]:
                raise ValueError("The participant did not return the recorded reply")
        return sample

    slowest = max(range(len(turns)), key=lambda i: turns[i]["relay_ms"])
    result = {"steps": len(turns), "drawn_frames": native["picture_stats"]["drawn"],
              "missing": sorted(expected - set(frames)), "opening": [point(i) for i in range(min(2, len(turns)))],
              "slowest": point(slowest), "median_round_trip_ms": median(r["relay_ms"] for r in turns),
              "seed": native["seed"], "seconds": native["elapsed_s"], "raw_score": native["score"],
              "saved_score": practice["gateway_row"]["score"]}
    return result, {r["frame"]: (r["image_sha256"],r["tool"],r["params"]) for r in turns}


def audit(stage, output, *, early_readers=False):
    sys.path[:0] = [str(stage / "source"), str(stage / "kit")]
    notebook = read(MAZE / "release.json")["notebook"]
    host = read(output / "host.json")
    if digest(stage / "sdcp-contest.ipynb") != notebook or host["notebook"] != notebook:
        raise ValueError("Notebook identity disagrees with the host")
    trial_notebook = notebook
    if early_readers:
        trial = read(HERE / "candidate.json")
        if host.get("candidate") != trial:
            raise ValueError("The host recorded a different candidate")
        trial_notebook = trial["notebook"]
    result = {}
    dates = EARLY_DATES if early_readers else DATES
    for board, day in dates.items():
        manifest = read(output / (board + "-archive.json"))
        archive = output / manifest["asset"]
        if archive.stat().st_size != manifest["bytes"] or digest(archive) != manifest["sha256"]:
            raise ValueError("Archive differs from its original manifest")
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            with zstd_members(archive) as members:
                members.extractall(folder, filter="data")
            before, a = measure(folder / (board+"-released"), day, notebook, early_readers and board != "july")
            after, b = measure(folder / (board+"-trial"), day, trial_notebook, not early_readers or board != "july")
        if before["seed"] != after["seed"]:
            raise ValueError("The two starts used different seeds")
        common = sorted(a.keys() & b.keys())
        roles = ("control", "candidate") if early_readers else ("ordinary", "timed")
        result[board] = {"date": day, roles[0]: before, roles[1]: after, "shared_frames": len(common),
                         "matching_pictures": sum(a[f][0] == b[f][0] for f in common),
                         "matching_actions": sum(a[f][1:] == b[f][1:] for f in common),
                         "first_picture_and_action_match": a.get(4) is not None and a[4] == b.get(4)}
    return {"notebook": notebook, "host": host["os"], "boards": result}


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("stage", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--early-readers", action="store_true")
    args = parser.parse_args()
    result = audit(args.stage.resolve(), args.output.resolve(), early_readers=args.early_readers)
    path = args.output / "scores-and-clocks.json"
    if args.check:
        if result != read(path):
            raise ValueError("Archived clocks differ from the published result")
    else:
        path.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
