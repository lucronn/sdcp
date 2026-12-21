"""Compare the live callback and gateway clocks on the 149 matched flight turns per host."""

import argparse
import gzip
import json
from math import ceil
from pathlib import Path
from statistics import median

from qualification import GAMES, HERE, PARENT, read


def summarize(clocks):
    durations = {
        "callback_cpu_ms": [row["agent_thread_cpu_ns"] / 1e6 for row in clocks],
        "callback_wall_ms": [row["agent_wall_ns"] / 1e6 for row in clocks],
        "round_trip_ms": [row["intervals"]["elapsed_ns"] / 1e6 for row in clocks],
    }
    return {
        key: {
            "median": median(values),
            "p95": sorted(values)[ceil(0.95 * len(values)) - 1],
        }
        for key, values in durations.items()
    }


def compare(host):
    game = "asteroid_capitalist"
    parent = read(PARENT / (host + "-public") / "circuit.json.gz")["games"][game]
    trial = read(HERE / (host + "-circuit.json.gz"))
    episode = next(e for e in trial["receipt"]["episodes"] if e["game"] == game)
    before = read(PARENT / (host + "-public") / "clocks.json.gz")[game]
    with gzip.open(HERE / (host + "-flight-clocks.jsonl.gz"), "rt") as file:
        after = [json.loads(line) for line in file]

    def actions(turns):
        return [(r["frame"], r["image_sha256"], r["tool"], r["params"]) for r in turns]

    assert actions(parent["turns"]) == actions(trial["turns"][game])
    assert tuple(trial["receipt"]["game_order"]) == GAMES
    for clocks, receipt in ((before, parent["receipt"]), (after, episode)):
        assert [r["frame"] for r in clocks] == list(range(4, 597, 4))
        assert all(
            r["ok"]
            and abs(r["relay_ms"] - r["intervals"]["elapsed_ns"] / 1e6) <= 0.00051
            and r["agent_clock"]["session"]
            == receipt["decision_timing"]["clock_session"]
            and r["agent_wall_ns"]
            == r["agent_clock"]["end_ns"] - r["agent_clock"]["start_ns"]
            for r in clocks
        )
    return dict(turns=len(after), installed=summarize(before), direct=summarize(after))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result = {host: compare(host) for host in ("mac", "linux")}
    if args.check:
        assert result == read(HERE / "live-times.json")
    print(json.dumps(result, indent=2))
