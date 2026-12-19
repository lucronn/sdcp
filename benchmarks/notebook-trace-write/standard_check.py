"""Pack and verify the ordinary practice reference, independently of the RPC diagnostic."""

import json
import sys
import tarfile
from hashlib import sha256
from io import BytesIO
from pathlib import Path

from journal import FRAMES, read_slots
from standard import AGENT_WRITE, NOTEBOOK

HERE = Path(__file__).resolve().parent


def pack(run, archive):
    receipt = json.loads((run / "practice.json").read_bytes())
    assert receipt["notebook_sha256"] == NOTEBOOK
    assert sha256((run / "notebook/agent.py").read_bytes()).hexdigest() == receipt["source_sha256"]
    ready = json.loads((run / "notebook/listening.json").read_bytes())
    assert ready["notebook_sha256"] == NOTEBOOK
    with tarfile.open(archive, "x:gz") as tape:
        for name in (
            "practice.json",
            "gga_run_details.json",
            "turns.jsonl",
            "decision-timings.jsonl",
            "notebook/agent-timings.jsonl",
            "submission.parquet",
            "best.jpg",
        ):
            tape.add(run / name, arcname=name, recursive=False)
        tape.add(run.with_name(run.name + "-writes.bin"), arcname="writes.bin", recursive=False)
        data = json.dumps(ready["profile_clock"]).encode()
        info = tarfile.TarInfo("profile-clock.json")
        info.size = len(data)
        tape.addfile(info, BytesIO(data))


def verify(archive, job):
    import polars as pl
    from PIL import Image

    sys.path[:0] = [
        str(HERE.parent / "decision-timing/ordinary-practice"),
        str(HERE.parent / "maze-exits"),
    ]
    from maze_pixels import counters
    from practice_timing import reply_intervals

    with tarfile.open(archive) as tape:

        def read(name):
            return tape.extractfile(name).read()

        receipt = json.loads(read("practice.json"))
        [game] = json.loads(read("gga_run_details.json"))["per_game_results"]
        session = json.loads(read("profile-clock.json"))["session"]
        turns = list(map(json.loads, read("turns.jsonl").splitlines()))
        events = read("notebook/agent-timings.jsonl").splitlines(keepends=True)
        clocks = list(map(json.loads, read("decision-timings.jsonl").splitlines()))
        writes = read_slots(read("writes.bin"), AGENT_WRITE)
        frames = [t["frame"] for t in turns]
        assert frames == list(writes) and set(frames) <= set(FRAMES)
        ids = json.loads((HERE.parent / "maze-july-board-filter/identity.json").read_bytes())
        assert receipt["notebook_sha256"] == ids["candidate"] == NOTEBOOK
        assert (
            receipt["source_sha256"] == ids["candidate_agent"]
            and receipt["practice_date"] == "2026-07-23"
        )
        assert (
            receipt["practice_request_builder"] == "reuse-tool-catalog"
            and receipt["wall_capped_s"] is None
        )
        assert len(turns) == receipt["steps"] == game["steps"] == game["cadence_stats"]["replies"]
        assert game["game_id"] == receipt["game"] == "blarglike" and game["status"] == "ok"
        assert receipt["seed"] == game["seed"] and receipt["game_s"] == game["elapsed_s"] == 30
        assert not any(game[k] for k in ("dropped", "action_errors"))
        assert not any(game["cadence_stats"][k] for k in ("refused", "dropped", "replaced"))
        assert not any(receipt[k] for k in ("dropped", "refused", "agent_errors"))
        assert pl.read_parquet(BytesIO(read("submission.parquet"))).to_dicts() == [
            receipt["gateway_row"]
        ]
        peak = receipt["displayed_peak"]
        picture = read("best.jpg")
        assert sha256(picture).hexdigest() == next(
            t["image_sha256"] for t in turns if t["frame"] == peak["frame"]
        )
        hud = counters(Image.open(BytesIO(picture)).convert("RGB"))
        assert (
            all(hud[k] == peak[k] for k in hud)
            and peak["score"] == peak["floor"] * peak["nutrients"]
        )
    missing = sorted(set(FRAMES) - set(frames))
    assert len(missing) == receipt["decision_grid"]["unobserved_points"]
    rows = []
    for i, (turn, line, clock) in enumerate(zip(turns, events, clocks, strict=True)):
        frame = turn["frame"]
        event = json.loads(line)
        assert event["ok"] and event["seconds"] == turn["seconds"] and event["frame"] == frame
        assert all(event[k] == clock[k] for k in event)
        assert reply_intervals(turn, event, session) == clock["intervals"]
        tid, start, cpu0, end, cpu1, size, digest = writes[frame]
        assert tid > 0 and len(line) == size and sha256(line).digest() == digest and cpu1 >= cpu0
        agent, gate = event["agent_clock"], turn["gateway_clock"]
        assert (
            job["start"]["monotonic_ns"]
            < gate["request_start_ns"]
            <= agent["end_ns"]
            <= start
            <= end
            <= gate["reply_ns"]
            < job["end"]["monotonic_ns"]
        )
        if i:
            assert turn["previous"]["ok"] and turn["previous"]["tool"] == turns[i - 1]["tool"]
        following = frames[i + 1] if i + 1 < len(frames) else 600
        skipped = list(range(frame + 4, following, 4))
        assert set(skipped) <= set(missing)
        rows.append(
            {
                "frame": frame,
                "action": [turn["tool"], turn["params"]],
                "bytes": size,
                "wall_ms": round((end - start) / 1e6, 4),
                "cpu_ms": round((cpu1 - cpu0) / 1e6, 4),
                "total_ms": turn["relay_ms"],
                "after_agent_ms": round(clock["intervals"]["agent_to_return_ns"] / 1e6, 4),
                "missing_after": skipped,
            }
        )
    return {
        "seed": receipt["seed"],
        "steps": len(frames),
        "missing": missing,
        "points": peak["score"],
        "slowest_write": max(rows, key=lambda r: r["wall_ms"]),
        "writes_over_50ms": [r for r in rows if r["wall_ms"] > 50],
        "followed_by_missing": [r for r in rows if r["missing_after"]],
    }


if __name__ == "__main__":
    pack(*(Path(a).resolve() for a in sys.argv[1:]))
