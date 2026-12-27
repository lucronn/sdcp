"""Recompute the comparison from the two unpacked practice archives."""
import argparse
from collections import Counter
import gzip
import json
from pathlib import Path
from statistics import median, quantiles

from build_trial import CAMERA, HERE, PARENT, read
from compare import CASES
from fresh import compare

PINS = {"selected": read(PARENT / "package.json"), "trial": read(HERE / "package.json")}


def camera_hash(case):
    if case == "nov12":
        return read(CAMERA.parents[1] / "mac-archives.json")["mac200-decisions.zst"]["sha256"]
    return read(CAMERA.parent / "archives.json")[f"ubuntu-{case}-trial-decisions.zst"]["sha256"]


def verify_replays(folder, case, reference):
    count, repeats = CASES[case]
    summary = read(folder / "summary.json")
    assert summary["case"] == case and summary["camera_sha256"] == camera_hash(case)
    assert len(summary["pairs"]) == repeats
    timings = {role: [] for role in PINS}
    for index, pair in enumerate(summary["pairs"]):
        assert pair["order"] == list(PINS)[::(-1 if index % 2 else 1)]
        for role, pin in PINS.items():
            run = folder / str(index + 1) / role
            evidence = read(run / "run.json")
            assert evidence == pair["runs"][role]
            assert all(evidence[key] == pin[key] for key in ("agent", "notebook"))
            times = read(run / "times.json")
            assert len(times) == count and all(t > 0 for t in times)
            assert sum(times) / 1e6 == evidence["total_ms"]
            assert quantiles(times, n=100, method="inclusive")[94] / 1e6 == evidence["p95_ms"]
            timings[role].append(times)
            with gzip.open(run / "states.json.gz") as f:
                states = json.load(f)
            assert len(states) == count == evidence["matches_recorded_actions"]
            for i, state in enumerate(states, 1):
                assert state["frame"] == 4 * i and state["action"] == state["recorded"]
                assert len(bytes.fromhex(state["jpeg"])) == 32
                state.pop("reduced")
            if case not in reference:
                reference[case] = states
            assert states == reference[case], f"Difference at {run}"
    medians = {role: dict(total_ms=median(sum(t) / 1e6 for t in clocks),
                          p95_ms=median(quantiles(t, n=100, method="inclusive")[94] / 1e6 for t in clocks))
               for role, clocks in timings.items()}
    assert medians == summary["medians"]
    before, after = medians.values()
    saved = 100 * (1 - after["total_ms"] / before["total_ms"])
    passed = saved >= -2
    if case == "nov16":
        passed = saved >= 4 and after["p95_ms"] < before["p95_ms"]
    assert saved == summary["cpu_saved_percent"] and passed == summary["passed"]
    peak = max(s["hud"].get("score", 0) for s in reference[case])
    report = dict(turns=count, pairs=repeats, peak=peak, medians=medians,
                  cpu_saved_percent=saved, passed=passed)
    if case == "nov16":
        report["stairs"] = verify_reads(folder, timings)
    return report


def verify_reads(folder, timings):
    traces = {role: read(folder / f"{role}-reads.json") for role in PINS}
    deep = {}
    report = {}
    for role, trace in traces.items():
        assert trace["notebook"] == PINS[role]["notebook"]
        assert len(trace["exact_tiles"]) == trace["calls"]["_maze_tile"]
        deep[role] = {r["frame"] for r in trace["exact_tiles"] if r["tile"] >= 300}
        report[role] = dict(lower_checks=len(deep[role]), calls=trace["calls"],
                            decoded_rgb_bytes=trace["total_rgb_bytes"])
    assert deep["trial"] <= deep["selected"]
    avoided = deep["selected"] - deep["trial"]
    for role, clocks in timings.items():
        sample = [c[f // 4 - 1] for f in avoided for c in clocks]
        report[role]["median_ms_on_changed_turns"] = median(sample) / 1e6
    report["changed_turns"] = len(avoided)
    return report


def verify(root, reference):
    assert read(root / "trial/package.json") == PINS["trial"]
    log = (root / "trial/installed-tests.txt").read_text().strip()
    assert f"Ran {PINS['trial']['installed_tests']} tests" in log and log.endswith("OK")
    ink = read(root / "nov16/evidence/ink.txt")
    assert ink == dict(rgb_colors=16777216, random_panels=512, random_glyphs=6685)
    cameras = {case: verify_replays(root / case / "evidence", case, reference) for case in CASES}
    fresh = root / "fresh/evidence"
    live = compare(fresh)
    assert live == read(fresh / "summary.json")
    receipts = {}
    for role in PINS:
        turns = [json.loads(line) for line in (fresh / role / "turns.jsonl").read_text().splitlines()]
        receipts[role] = [row["previous"]["run_frame"] for row in turns[1:]]
        live[role]["visible_boards"] = sum(bool(r.get("maze_tiles")) for r in turns)
        live[role]["visible_hud"] = sum(bool(r.get("hud")) for r in turns)
    differences = Counter(b - a for a, b in zip(receipts["selected"], receipts["trial"], strict=True))
    assert differences[0] == live["same_execution_frame"]
    live["execution_frame_delta"] = {str(k): differences[k] for k in sorted(differences)}
    return dict(replays=cameras, fresh=live, ink=ink)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mac", type=Path)
    parser.add_argument("ubuntu", type=Path)
    args = parser.parse_args()
    common = {}
    report = {name: verify(folder, common) for name, folder in vars(args).items()}
    print(json.dumps(report, indent=2))
