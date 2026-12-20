"""Read the ordinary CLI reports and recalculate its frame totals and callback overlap."""

import argparse
from bisect import bisect_right
import gzip
from hashlib import sha256
from io import BytesIO, StringIO
import json
from pathlib import Path
import re
import sys
import tarfile

from PIL import Image
import polars as pl

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[3]
sys.path.insert(0, str(BENCH / "maze-exits"))
from maze_pixels import counters
sys.path.insert(0, str(BENCH / "mapped-practice-clocks"))
from practice_clock_file import MappedTimingReader


def lines(data):
    return [json.loads(line) for line in data.splitlines()]


def callback_time_in_frames(callbacks, frames):
    """Integrate recorded frame intervals at each callback boundary."""
    starts = [row["start_ns"] for row in frames]
    ends = [row["end_ns"] for row in frames]
    elapsed = [0]
    for i, (a, b) in enumerate(zip(starts, ends, strict=True)):
        assert a <= b and (i == 0 or ends[i-1] <= a)
        elapsed.append(elapsed[-1] + b - a)

    def covered(t):
        i = bisect_right(ends, t)
        if i == len(ends):
            return elapsed[-1]
        return elapsed[i] + max(0, t - starts[i])

    return sum(covered(row["end_ns"]) - covered(row["start_ns"]) for row in callbacks)


def verify(path, mode, *, seconds=6):
    with tarfile.open(path, "r|xz") as src:
        files = {m.name: src.extractfile(m).read() for m in src}
    def read(path):
        return json.loads(files[str(path)])

    root = read("practice.json")
    issued = read("capture.json")
    native = {r["game_id"]: r for r in read("gga_run_details.json")["per_game_results"]}
    scores = {r["game_id"]: r["score"] for r in pl.read_parquet(BytesIO(files["submission.parquet"])).to_dicts()}
    selected = json.loads((BENCH / "growing-trail/vacated/identity.json").read_bytes())["candidate"]
    assert root["notebook_sha256"] == read("notebook/listening.json")["notebook_sha256"] == selected
    assert root["source_sha256"] == issued["agent"]
    trace_files = set()
    games = {}
    for e in root.get("episodes", [root]):
        name = e["game"]
        folder = Path(e["evidence_directory"])
        raw = native[name]
        assert e == read(folder / "practice.json")
        assert raw["status"] == "ok" and e["game_s"] == raw["elapsed_s"] == seconds
        assert raw["render_stats"]["wall_capped_s"] is None and e["gateway_row"]["score"] == scores[name]
        assert e["agent_errors"] == e["refused"] == e["dropped"] == 0
        turns = lines(files[str(folder / "turns.jsonl")])
        assert len(turns) == raw["steps"] == raw["cadence_stats"]["replies"] > 0
        first = turns[0]
        assert sha256(files[str(folder / "opening" / f"{first['frame']:05d}.jpg")]).hexdigest() == first["image_sha256"]
        game = dict(seconds=e["game_s"], replies=len(turns), opening=first["image_sha256"])
        if name == "blarglike":
            best = read(folder / "best.json")
            picture = files[str(folder / "best.jpg")]
            assert sha256(picture).hexdigest() == next(r["image_sha256"] for r in turns if r["frame"] == best["frame"])
            with Image.open(BytesIO(picture)) as image:
                assert counters(image)["score"] == best["score"] == e["displayed_peak"]["score"]
            game["maze_score"] = best["score"]
        if mode == "default":
            assert "render_timing" not in e and "decision_timing" not in e
        else:
            report = e["render_timing"]
            assert report["attempt"] == 1
            trace_files.add(report["file"])
            records = lines(gzip.decompress(files[report["file"]]))
            expected_frames = round(seconds * first["fps"])
            assert expected_frames > 0 and [r["after"] for r in records] == list(range(1, expected_frames + 1))
            assert report["frame_calls"] == expected_frames and report["unfinished_frame_calls"] == 0
            for r in records:
                (tick,), (picture,) = r["tick"], r["picture"]
                assert r["completed"] and r["before"] + 1 == r["after"]
                ordered = [r["start_ns"], *tick, *picture, r["end_ns"]]
                assert ordered == sorted(ordered)
            def duration(field):
                return sum(end-start for r in records for start,end in r[field])
            assert sum(r["end_ns"]-r["start_ns"] for r in records) == report["frame_ns"]
            assert duration("tick") == report["tick_ns"] and duration("picture") == report["picture_wait_ns"]
            game.update(frames=report["frame_calls"], frame_ns=report["frame_ns"], picture_wait_ns=duration("picture"))
            if mode in {"joined", "mapped"}:
                joined = lines(files[str(folder / "decision-timings.jsonl")])
                assert [j["frame"] for j in joined] == [t["frame"] for t in turns]
                callbacks = [j["agent_clock"] for j in joined]
                if mode == "mapped":
                    session = read("notebook/listening.json")["profile_clock"]["session"]
                    reader = MappedTimingReader(BytesIO(files["notebook/agent-timings.bin"]), StringIO(), session)
                    events = [json.loads(line) for line in iter(reader.readline, "")]
                    assert [(e["frame"], e["agent_clock"]) for e in events] == [
                        (j["frame"], j["agent_clock"]) for j in joined
                    ]
                total = sum(c["end_ns"]-c["start_ns"] for c in callbacks)
                overlap = callback_time_in_frames(callbacks, records)
                assert len(callbacks) == report["callbacks"] and total == report["callback_ns"]
                assert overlap == report["callback_during_frames_ns"] <= total
                game.update(callback_ns=total, callback_during_frames_ns=overlap)
            else:
                assert "callbacks" not in report and "decision_timing" not in e
        games[name] = game
    assert ("notebook/agent-timings.bin" in files) == (mode == "mapped")
    assert set(issued["render_files"]) == trace_files
    assert set(native) == set(scores) == set(games)
    return dict(runner=issued["runner"], notebook=selected, mode=mode, games=games)


def verify_installs(runs):
    directory = HERE / "install"
    files = {
        "practice_render_clock.py": HERE / "practice_render_clock.py",
        "tests/test_practice_render_clock.py": HERE / "test_practice_render_clock.py",
    }
    previous = {
        "mac": "93a6735985506a9a030ec30fae7e6e36f5612f566063770f76891ab2ca360d38",
        "linux": "3900da81d4982d3a1f45d35ddd5bd15cf8a7a274f293cc23f47e44ad63cc2652",
    }
    installed = {}
    for host, predecessor in previous.items():
        receipt = json.loads((directory / f"{host}.json").read_bytes())
        assert receipt["before"] == {**dict.fromkeys(files), "practice_notebook.py": predecessor}
        after = receipt["after"]
        assert set(after) == {*files, "practice_notebook.py"}
        for name, path in files.items():
            assert after[name] == sha256(path.read_bytes()).hexdigest()
        assert all(run["runner"] == after["practice_notebook.py"]
                   for role, run in runs.items() if role.startswith(host + "-"))
        suite = (directory / f"{host}-suite.txt").read_text()
        passed = re.search(r"^Ran (\d+) tests? in [\d.]+s\s+OK\s*\Z", suite, re.M)
        assert passed is not None, f"Incomplete {host} test suite"
        installed[host] = dict(runner=after["practice_notebook.py"], tests=int(passed[1]))
    return installed


def all_runs():
    roles = {"mac-default": "default", "mac-four": "joined", "mac-browser": "browser",
             "mac-installed-live": "mapped", "linux-maze": "joined"}
    result = {role: verify(HERE / (role + ".tar.xz"), mode) for role, mode in roles.items()}
    default = result["mac-default"]["games"]["blarglike"]
    matched = result["mac-four"]["games"]["blarglike"]
    assert default["opening"] == matched["opening"] and default["maze_score"] == matched["maze_score"]
    assert len(result["mac-four"]["games"]) == 4
    return dict(installed=verify_installs(result), runs=result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file", type=Path)
    parser.add_argument("--mode", choices=("default", "joined", "browser", "mapped"))
    parser.add_argument("--seconds", type=float, default=6, help="Expected game duration for --file.")
    args = parser.parse_args()
    print(json.dumps(verify(args.file, args.mode, seconds=args.seconds) if args.file else all_runs(), indent=2))
