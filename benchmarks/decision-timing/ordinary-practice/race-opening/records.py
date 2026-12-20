"""Read the ordinary run archives and reconcile their opening event clocks."""

import json
import sys
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[2]
sys.path[:0] = [
    str(BENCH / "unfamiliar-paddle"),
    str(BENCH / "decision-timing/notebook-cpu"),
    str(BENCH / "decision-timing/decision-grid"),
]
from check_circuits import circuit
from check_external import contents
from practice_timing import following_gap, reply_intervals


def read(path):
    return json.loads(path.read_bytes())


def first_call(archive, notebook, image):
    card, rows = circuit(archive, notebook, {"off_line"}, 6)
    first, second = list(rows["off_line"].values())[:2]
    files = contents(archive)
    raw = json.loads(files["notebook/agent-timings.jsonl"].splitlines()[0])
    paired = json.loads(files["decision-timings.jsonl"].splitlines()[0])
    assert first["frame"] == raw["frame"] == paired["frame"] == 4
    assert first["seconds"] == raw["seconds"] == paired["seconds"]
    assert first["image_sha256"] == sha256(image.read_bytes()).hexdigest()
    session = raw["agent_clock"]["session"]
    times = reply_intervals(first, raw, session)
    assert (
        times == paired["intervals"]
        and paired["agent_thread_cpu_ns"] == raw["agent_thread_cpu_ns"]
    )
    gap = following_gap(first, second)
    assert gap == paired.get("following_gap") and raw["ok"] and paired["ok"]
    game = card["games"]["off_line"]
    return {
        "notebook": card["served"]["notebook"],
        "agent": card["served"]["agent"],
        "session": session,
        "seed": game["seed"],
        "jpeg": first["image_sha256"],
        "action": [first["tool"], first["params"]],
        "next_frame": second["frame"],
        "receipt": second["previous"],
        "gateway_ms": times["elapsed_ns"] / 1e6,
        "callback_ms": times["agent_ns"] / 1e6,
        "thread_ms": raw["agent_thread_cpu_ns"] / 1e6,
        "missing": game["missed"],
        "turns": game["turns"],
        "score": game["outcome"]["points"],
        "control_errors": game["errors"] + game["refused"] + game["dropped"],
    }


def diagnostic(trial=False):
    book = read(HERE / "protocol.json")["candidate" if trial else "parent"]
    name = "diagnostic-trial" if trial else "diagnostic"
    opening = first_call(HERE / (name + ".tar.xz"), book, HERE / "race-opening.jpg")
    probe = read(HERE / (name + "-opening.json"))
    assert probe["jpeg_registered"] == trial
    assert (
        probe["session"],
        probe["frame"],
        probe["jpeg"],
        [probe["tool"], probe["params"]],
    ) == (opening["session"], 4, opening["jpeg"], opening["action"])
    spans = probe["spans"]
    assert opening["callback_ms"] >= spans["decision"]["wall_ns"] / 1e6
    for parent, child in (
        ("decision", "track_image"),
        ("decision", "race_colors"),
        ("track_image", "PIL.open"),
        ("PIL.open", "PIL.preinit"),
        ("race_colors", "race_color_tables"),
    ):
        assert spans[parent]["wall_ns"] >= spans[child]["wall_ns"] >= 0
    assert (
        spans["track_image"]["wall_ns"] + spans["race_colors"]["wall_ns"]
        <= spans["decision"]["wall_ns"]
    )
    calibration = read(HERE / "calibration.json")
    sleep, busy = [calibration["spans"][name] for name in ("sleep", "contended")]
    assert calibration["passed"] and sleep["voluntary"] >= 1
    assert sleep["wall_ns"] - sleep["cpu_ns"] - sleep["wait_ns"] > 150_000_000
    assert min(busy["cpu_ns"], busy["wait_ns"]) > 35_000_000
    return {
        "opening": opening,
        "milliseconds": {
            name: {
                "elapsed": round(d["wall_ns"] / 1e6, 3),
                "thread": round(d["cpu_ns"] / 1e6, 3),
                "runnable_wait": round(d["wait_ns"] / 1e6, 3),
                "unaccounted": round(
                    (d["wall_ns"] - d["cpu_ns"] - d["wait_ns"]) / 1e6, 3
                ),
                "major_faults": d["major_faults"],
            }
            for name, d in spans.items()
        },
    }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trial", action="store_true")
    print(json.dumps(diagnostic(parser.parse_args().trial), indent=2))
