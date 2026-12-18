"""Read the separate Linux diagnostic and reconcile line and kernel clocks per maze turn."""
from collections import defaultdict
from copy import deepcopy
from hashlib import sha256
import gzip
import json
import sys

from check import HERE, compare_pair, read

COLUMNS = ["wall_ns", "thread_ns", "user_us", "system_us", "minor_faults", "major_faults",
           "voluntary_switches", "involuntary_switches"]
NORMALIZER = "bb8f03458befaf52c5991e182db6c7ec9a96cdd2866c29d01c3b6127b6e3d6cd"


def journal(path):
    return [json.loads(s) for s in gzip.decompress(path.read_bytes()).splitlines()]


def durations(timeline, first, lines):
    assert timeline[0][0] == "call" and [r[0] for r in timeline[-2:]] == ["return", "done"]
    assert sum(a[0] == "call" for a in timeline) == 1 and sum(a[0] == "return" for a in timeline) == 1
    buckets = defaultdict(lambda: [0] * len(COLUMNS))
    previous, prior = "entry", [0] * len(COLUMNS)
    for label, values in timeline:
        if type(label) is int:
            assert first <= label < first + len(lines)
        else:
            assert label in ("call", "return", "done")
        assert len(values) == len(COLUMNS) and all(type(x) is int for x in values)
        for i, value in enumerate(values):
            assert value >= prior[i]
            buckets[previous][i] += value - prior[i]
        previous, prior = str(label), values
    assert all(sum(a[i] for a in buckets.values()) == prior[i] for i in range(len(COLUMNS)))
    return dict(buckets), prior


def verify(files, stages, records, baseline):
    study = compare_pair(files, stages, baseline)
    info, *traces = records
    lines, first = info["lines"], info["first_line"]
    assert info["source"] == files["agent"] and info["columns"] == COLUMNS
    assert first == 1003 and sha256("".join(lines).encode()).hexdigest() == NORMALIZER
    calls = []
    for trace, step in zip(traces, stages, strict=True):
        assert (trace["frame"], trace["seconds"]) == (step["frame"], step["seconds"])
        normalizations = [s for s in step["spans"] if s[0] == "normalize"]
        for timeline, (_, _, start, stop) in zip(trace["calls"], normalizations, strict=True):
            buckets, total = durations(timeline, first, lines)
            assert 0 < total[0] <= stop[0] - start[0] and 0 < total[1] <= stop[1] - start[1]
            heavy = sorted(buckets.items(), key=lambda b: -b[1][1])[:3]
            calls.append(dict(frame=step["frame"], all=dict(zip(COLUMNS, total)),
                              stage_cpu_ns=stop[1] - start[1], measured_agent_cpu_ns=step["end"][1],
                              costliest=[dict(line=k, text=lines[int(k)-first].strip() if k.isdigit() else k,
                                              **dict(zip(COLUMNS, v))) for k, v in heavy]))
    assert calls
    calls.sort(key=lambda t: -t["all"]["thread_ns"])
    return dict(games=study["games"], before_gap=study["before_gap"], maze_pictured_peak=study["maze_pictured_peak"],
                maze_floor_at_peak=study["maze_floor_at_peak"], notebook=study["notebook"],
                same_five_opening_pictures_and_controls=study["same_five_opening_pictures_and_controls"],
                normalizations=len(calls), totals={k: sum(r["all"][k] for r in calls) for k in COLUMNS},
                top_normalizations=calls[:5], frame20=next((r for r in calls if r["frame"] == 20), None),
                gc_turns=study["gc_turns"], total_gc_cpu_ns=study["total_gc_cpu_ns"])


def check():
    files = read(HERE / "line-circuit.json.gz")
    baseline = read(HERE.parent / "race-request-preparation/linux-circuit.json.gz")
    stages = journal(HERE / "line-stages.jsonl.gz")
    records = journal(HERE / "line-events.jsonl.gz")
    answer = verify(files, stages, records, baseline)
    for mutation in ("frame", "code", "line", "system", "call"):
        bad = deepcopy(records)
        if mutation == "frame":
            bad[-1]["frame"] += 4
        elif mutation == "code":
            bad[0]["lines"][0] += " "
        elif mutation == "line":
            bad[1]["calls"][0][1][0] = 0
        elif mutation == "system":
            bad[1]["calls"][0][-1][1][3] = -1
        else:
            bad[1]["calls"].clear()
        try:
            verify(files, stages, bad, baseline)
        except (AssertionError, ValueError):
            continue
        raise ValueError("Accepted corrupt line trace: " + mutation)
    return answer


if __name__ == "__main__":
    answer = check()
    if sys.argv[1:] == ["--print"]:
        print(json.dumps(answer, indent=2))
    else:
        assert answer == json.loads((HERE / "line-results.json").read_text())
        print("Verified Linux source lines and eight per-thread counters for every measured normalization.")
