"""Replay the ordinary post-game reporter against the native participant and gateway journals."""

import argparse
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "decision-grid"))
from check import BENCH, BLOCKS, circuit, contents, clock_trace, records
from practice_timing import reconcile_calls


def replay(gateway, participant, published, receipt=None):
    turns = records(gateway)
    agents = records(participant)
    saved = records(published)
    gaps, _ = clock_trace({t["frame"]: t for t in turns}, agents, saved)
    with TemporaryDirectory() as temp:
        folder = Path(temp)
        (folder / "turns.jsonl").write_bytes(gateway)
        result = reconcile_calls(
            StringIO(participant.decode()),
            folder,
            expected_session=agents[0]["agent_clock"]["session"],
        )
        assert (folder / result["file"]).read_bytes() == published
    if receipt is not None:
        assert result == receipt
    examples = result["longest_gap_replies"]
    assert result["gap_replies"] == len(gaps) and result[
        "bounded_missing_frames"
    ] == sum(len(g["missing"]) for g in gaps)
    by_frame = {r["frame"]: r for r in saved}
    ordered = sorted(
        gaps, key=lambda g: -by_frame[g["after"]]["intervals"]["elapsed_ns"]
    )[:8]
    for g, e in zip(ordered, examples, strict=True):
        row = by_frame[g["after"]]
        assert e == dict(
            frame=g["after"],
            next_frame=g["next_frame"],
            first_missing=g["missing"][0],
            last_missing=g["missing"][-1],
            missed=len(g["missing"]),
            intervals=row["intervals"],
            agent_thread_cpu_ns=row["agent_thread_cpu_ns"],
        )
    return dict(
        turns=len(turns),
        timing_journal_sha256=sha256(published).hexdigest(),
        gaps=result["gap_replies"],
        missed=result["bounded_missing_frames"],
        example_frames=[e["frame"] for e in examples],
    )


def check():
    clocks = contents(HERE / "historical-clocks.tar.xz")
    result = {}
    for group in ("first", "repeat"):
        for role in ("control", "trial"):
            tag = f"{group}-{role}"
            if group == "first":
                base = BENCH / "growing-trail/vacated" if role == "control" else BLOCKS
                raw = contents(base / "linux-trial.tar.xz")[
                    "games/asteroid_capitalist/turns.jsonl"
                ]
            else:
                raw = contents(
                    BLOCKS / "repeats" / (role + "-asteroid_capitalist.tar.xz")
                )["turns.jsonl"]
            result[tag] = replay(
                raw,
                clocks[tag + "/agent-timings.jsonl"],
                clocks[tag + "/decision-timings.jsonl"],
            )
    return result


def installed():
    folder = HERE / "reporter"
    notebook = json.loads((BLOCKS / "selection.json").read_bytes())["active_notebook"]
    code = sha256((HERE / "practice_timing.py").read_bytes()).hexdigest()
    test = sha256((HERE / "test_gap_report.py").read_bytes()).hexdigest()
    hosts = {}
    for host in ("mac", "linux"):
        deploy = json.loads((folder / f"{host}-installed.json").read_bytes())
        assert deploy["reporter"] == code and deploy["test"] == test
        tests = (folder / f"{host}-suite.txt").read_text()
        suite = re.search(r"^Ran (\d+) tests in [\d.]+s\s+OK\s*\Z", tests, re.M)
        assert suite and int(suite[1]) >= 353
        path = folder / f"{host}-maze.tar.xz"
        run, _ = circuit(path, notebook, {"blarglike"}, 6)
        maze = run["games"]["blarglike"]
        files = contents(path)
        practice = json.loads(files["practice.json"])
        proof = replay(
            files["turns.jsonl"],
            files["notebook/agent-timings.jsonl"],
            files["decision-timings.jsonl"],
            practice["decision_timing"],
        )
        assert proof["turns"] == maze["turns"] and maze["turns"] + maze["missed"] == 29
        hosts[host] = dict(
            tests=int(suite[1]),
            served=run["served"]["notebook"],
            maze_points=maze["outcome"]["points"],
            scheduled=29,
            **proof,
        )
        if host == "linux":
            assert (
                json.loads((folder / "linux-tested-install.json").read_bytes())
                == deploy
            )
            native = (folder / "linux-native-suite.txt").read_text()
            passed = re.search(r"^Ran (\d+) tests in [\d.]+s\s+OK\s*\Z", native, re.M)
            assert passed
            hosts[host]["native_checkout_tests"] = int(passed[1])
    return dict(reporter=code, hosts=hosts)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--installed",
        action="store_true",
        help="Verify the reports from both active practice installations.",
    )
    print(json.dumps(installed() if p.parse_args().installed else check(), indent=2))
