"""Reconcile the board readings, complete callback timings and four live circuits."""
import argparse
import gzip
from hashlib import sha256
from io import BytesIO
from itertools import pairwise
import json
from math import ceil
from pathlib import Path
from runpy import run_path
from statistics import median
import sys
import tarfile

from PIL import Image

HERE = Path(__file__).resolve().parent


def read(path):
    data = path.read_bytes()
    return json.loads(gzip.decompress(data) if path.suffix == ".gz" else data)


def measurements(asset=None):
    reference = run_path(str(HERE.parent / "prefix_check.py"))["verify"](asset)
    with tarfile.open(HERE.parent / "linux/profiled.tar.xz") as tape:
        original = [row for row in map(json.loads, tape.extractfile("games/blarglike/turns.jsonl"))
                    if row["frame"] <= 512]
    optical = read(HERE / "mac-optics.json.gz")
    assert optical == read(HERE / "linux-optics.json.gz")
    assert len(optical["synthetic"]) == 12 and len(optical["formats"]) == 5
    rows = optical["rows"]
    assert len(rows) == optical["observations"] == len(original) == 128
    for row, turn in zip(rows, original, strict=True):
        assert (row["frame"], row["sha256"]) == (turn["frame"], turn["image_sha256"])
    boards = {r["sha256"]: r["board"] for r in rows}
    assert len(boards) == optical["unique_pictures"] == 111
    assert all(r["board"] == boards[r["sha256"]] for r in rows)
    if asset:
        tile = 1000/22
        x, y = (1600-30*tile)/2, (1000-20*tile)/2
        with tarfile.open(asset, "r|xz") as tape:
            for member in tape:
                if not member.name.endswith(".jpg"):
                    continue
                with Image.open(BytesIO(tape.extractfile(member).read())) as im:
                    direct = im.resize((720,480), Image.Resampling.BILINEAR, box=(x,y,x+30*tile,y+20*tile))
                assert sha256(direct.tobytes()).hexdigest() == boards[Path(member.name).stem]
    hosts = {}
    for host in ("mac", "linux"):
        samples = read(HERE / f"{host}-pairs.json.gz")
        assert samples["host"] == host and len(samples["pairs"]) == 7
        result = {}
        for metric in ("cpu_ns", "wall_ns"):
            totals = {"parent": [], "candidate": []}
            last = {"parent": [], "candidate": []}
            for i, pair in enumerate(samples["pairs"]):
                order = ["candidate", "parent"] if i % 2 == 0 else ["parent", "candidate"]
                assert pair["order"] == order
                for role in order:
                    run = pair["readings"][role]
                    assert run["actions_sha256"] == reference["actions_sha256"]
                    values = run[metric]
                    assert len(values) == 128 and all(type(v) is int and v > 0 for v in values)
                    totals[role].append(sum(values))
                    last[role].append(values[-1])
            reductions = [100*(1-c/p) for p,c in zip(totals["parent"], totals["candidate"], strict=True)]
            result[metric] = dict(median_total_ms={key:round(median(v)/1e6,3) for key,v in totals.items()},
                                  median_frame_512_ms={key:round(median(v)/1e6,3) for key,v in last.items()},
                                  median_paired_reduction_percent=round(median(reductions),3),
                                  pairs_faster=sum(value>0 for value in reductions))
            if metric == "cpu_ns":
                result["passed"] = median(reductions) >= 15
        hosts[host] = result
    return dict(turns=len(rows), unique_pictures=len(boards), bytes_per_board=720*480*3,
                actions_sha256=reference["actions_sha256"], hosts=hosts)


def video_work(asset=None):
    calls = read(HERE / "filter-calls.json")
    work = read(HERE / "frame-work.json")
    inputs = {r["frame"]:r["sha256"] for r in read(HERE / "mac-optics.json.gz")["rows"]}
    measured = read(HERE / "measurements.json")
    by_frame = {r["current"][0]:r for r in calls["calls"]}
    assert calls["actions_sha256"] == measured["actions_sha256"]
    assert len(by_frame) == len(calls["calls"]) == work["resizes"]
    assert list(inputs) == [r["frame"] for r in work["frames_shown"]]
    assert len(inputs) == work["frames"] and work["strips_per_board"] == 14400
    if asset:
        assert sha256(asset.read_bytes()).hexdigest() == read(HERE.parent / "prefix-asset.json")["sha256"]
        with tarfile.open(asset) as tape:
            photos = {Path(m.name).stem:tape.extractfile(m).read() for m in tape if m.name.endswith(".jpg")}
        source = HERE.parents[2] / "maze-exact-reuse"
        sys.path.insert(0, str(source))
        count = run_path(str(source / "verify.py"))["refresh_count"]
        tile = 1000/22
        left, top = (1600-30*tile)/2, (1000-20*tile)/2
        box = (left,top,left+30*tile,top+20*tile)
    previous = None
    for row in work["frames_shown"]:
        f = row["frame"]
        assert row["filter_called"] == (f in by_frame)
        if f not in by_frame:
            assert row["refreshed"] == 0
            continue
        call = by_frame[f]
        assert call["current"] == [f,inputs[f]]
        assert call["previous"] is None or call["previous"] == previous
        assert 0 <= row["refreshed"] <= work["strips_per_board"]
        if asset:
            with Image.open(BytesIO(photos[inputs[f]])) as im:
                current = im.copy()
            expected = count(prior_image,current,box) if call["previous"] else work["strips_per_board"]
            assert row["refreshed"] == expected
            prior_image = current
        previous = call["current"]
    return dict(frames=len(inputs), filter_calls=len(by_frame), final_turn=work["frames_shown"][-1],
                total_strips_resized=sum(r["refreshed"] for r in work["frames_shown"]))


def circuits():
    study = HERE.parents[1] / "qualification"
    sys.path.insert(0, str(study))
    helpers = run_path(str(study / "check.py"))
    earlier, selected = helpers["prior"], helpers["IDS"]["parent"]
    build = read(HERE / "identity.json")
    ids = dict(candidate=build["candidate"], candidate_agent=build["candidate_sources"]["agent.py"])
    results = {}
    for host in ("mac", "linux"):
        baseline, _ = earlier["circuit"](earlier["ROTATION"] / (host+"-trial.tar.xz"), selected)
        modes = ("ordinary", "profiled") if host == "mac" else ("profiled", "ordinary")
        jobs = []
        results[host] = {}
        for mode in modes:
            folder = HERE / host
            job = read(folder / (mode+".job.json"))
            assert (job["host"], job["slot"], job["notebook"]) == (host, mode, ids["candidate"])
            assert job["role"] == "candidate" and job["end_ns"] > job["start_ns"]
            jobs.append(job)
            record, games = earlier["ordinary_mode"](folder, mode, ids, baseline)
            _, _, files = earlier["measured"](folder, mode, ids["candidate"])
            gaps = []
            for game, turns in games.items():
                clock = {}
                if mode == "profiled":
                    clock = {r["frame"]:r for r in map(json.loads, files[f"games/{game}/decision-timings.jsonl"].splitlines())}
                for frame, following in pairwise(turns):
                    stride = turns[frame]["grid_frames"]
                    if following == frame+stride:
                        continue
                    row = turns[frame]
                    gap = dict(game=game, frame=frame, next_frame=following, picture=row["image_sha256"],
                               missing=list(range(frame+stride,following,stride)), reply_ms=row["relay_ms"],
                               action=[row["tool"],row["params"]], acknowledgment=turns[following]["previous"])
                    if frame in clock:
                        gap["intervals_ms"] = earlier["clock_parts_ms"](row,clock[frame])
                    gaps.append(gap)
            result = dict(record, interior_gaps=gaps)
            if host == "linux":
                _, older, older_files = earlier["measured"](HERE.parent / host, mode, build["parent"])
                comparison = {}
                for role, turns, archive in (("parent", older["blarglike"], older_files),
                                              ("candidate", games["blarglike"], files)):
                    row = turns.get(512)
                    if row is None:
                        comparison[role] = None
                        continue
                    after = next((f for f in turns if f > 512), None)
                    entry = dict(image=row["image_sha256"], action=[row["tool"],row["params"]],
                                 reply_ms=row["relay_ms"], next_frame=after,
                                 next_receipt=turns[after]["previous"] if after else None)
                    if mode == "profiled":
                        clocks = map(json.loads, archive["games/blarglike/decision-timings.jsonl"].splitlines())
                        sample = next(r for r in clocks if r["frame"] == 512)
                        entry["intervals_ms"] = earlier["clock_parts_ms"](row, sample)
                        entry["participant_cpu_ms"] = round(sample["agent_thread_cpu_ns"]/1e6, 3)
                    comparison[role] = entry
                both = list(comparison.values())
                comparison["same_picture_and_action"] = all(both) and all(
                    both[0][key] == both[1][key] for key in ("image","action"))
                result["frame_512"] = comparison
            results[host][mode] = result
        assert jobs[0]["end_ns"] <= jobs[1]["start_ns"]
    return results


def april():
    study = HERE.parents[1] / "qualification"
    sys.path.insert(0, str(study))
    helpers = run_path(str(study / "check.py"))
    build = read(HERE / "identity.json")
    ids = {"nearby":build["parent"], "nearby_agent":build["previous_sources"]["agent.py"],
           "candidate":build["candidate"], "candidate_agent":build["candidate_sources"]["agent.py"]}
    first, old, _, first_job = helpers["maze_run"]("april","nearby","2026-04-24",
        folder=HERE.parent/"mac",identities=ids,allow_first_floor_pair=True)
    new, current, files, new_job = helpers["maze_run"]("april","candidate","2026-04-24",
        folder=HERE/"mac",identities=ids,allow_first_floor_pair=True)
    assert first["seed"] == new["seed"] and first["opening_walls_sha256"] == new["opening_walls_sha256"]
    assert first_job["end_ns"] < new_job["start_ns"]
    assert read(HERE/"mac/profiled.job.json")["end_ns"] <= new_job["start_ns"]
    changes = helpers["forks"](old, current)
    fork = changes["first_changed_reply_on_shared_picture"]
    if fork:
        frame = fork["frame"]
        digest = sha256(files[f"fork-{frame}.jpg"]).hexdigest()
        assert digest == old[frame]["image_sha256"] == current[frame]["image_sha256"]
        fork["picture"] = digest
    times = {"new_picture":[], "repeated_picture":[]}
    keys = ("image_sha256","tool","params")
    for frame,r in current.items():
        previous = frame-r["grid_frames"]
        if frame not in old or previous not in old or previous not in current:
            continue
        if any(old[frame][key] != r[key] for key in keys):
            continue
        if old[previous]["image_sha256"] != current[previous]["image_sha256"]:
            continue
        repeated = current[previous]["image_sha256"] == r["image_sha256"]
        times["repeated_picture" if repeated else "new_picture"].append([old[frame]["relay_ms"],r["relay_ms"]])
    timings = {}
    for category, pairs in times.items():
        summary = {"matched_turns":len(pairs)}
        for role, samples in zip(("parent","candidate"),zip(*pairs)):
            ordered = sorted(samples)
            summary[role] = dict(median_ms=round(median(ordered),3),p95_ms=ordered[ceil(.95*len(ordered))-1])
        timings[category] = summary
    assert first["peak"]["score"] == 10320 and first["full_and_clean"]
    return dict(parent=first,candidate=new,comparison=changes,relay_ms=timings,
                passed=new["full_and_clean"] and new["game_seconds"]==600 and new["peak"]["score"]>=10320)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=("measurements", "video", "circuits", "april"))
    parser.add_argument("--asset", type=Path)
    args = parser.parse_args()
    sys.path.insert(0, str(HERE.parent))
    if args.kind == "measurements":
        result = measurements(args.asset)
    elif args.kind == "video":
        result = video_work(args.asset)
    elif args.kind == "april":
        result = april()
    else:
        result = circuits()
    print(json.dumps(result, indent=2))
