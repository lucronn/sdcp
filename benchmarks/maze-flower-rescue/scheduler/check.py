"""Join scheduling clocks only on the same Linux process and thread for each turn."""
import argparse
import gzip
import json
from pathlib import Path
import sys

SPANS = {
    "request_preparation": ("gateway", "request_start", "request_done"),
    "client_wait": ("gateway", "client_send", "client_return"),
    "server_handler": ("notebook", "server_enter", "server_return"),
    "agent": ("notebook", "agent_start", "agent_done"),
}


def read(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def milliseconds(nanoseconds):
    return round(nanoseconds / 1e6, 3)


def scheduling(row, first, last, pid):
    a, b = (row["scheduler"][k] for k in (first, last))
    assert a[2:4] == b[2:4] and a[2] == pid and a[3] > 0
    assert 0 <= a[0] <= a[1] <= b[0] <= b[1] and a[1] == row[first][0] and b[1] == row[last][0]
    assert all(bb >= aa >= 0 for aa, bb in zip(a[4:], b[4:], strict=True))
    return dict(wall_ms=milliseconds(b[1]-a[1]), thread_cpu_ms=milliseconds(row[last][1]-row[first][1]),
                runnable_wait_ms=milliseconds(b[5]-a[5]), schedules=b[6]-a[6],
                boundary_read_ms=milliseconds((a[1]-a[0])+(b[1]-b[0])))


def measure(benchmarks, circuit, journal):
    sys.path.insert(0, str(benchmarks/"decision-timing/rpc-boundaries"))
    from join_trace import join
    sys.path.insert(0, str(benchmarks/"maze-next-refill"))
    from circuit import check as check_game
    delivery = check_game(circuit, benchmarks/"maze-flower-rescue/identity.json")
    run = read(circuit/"circuit.json.gz")
    trace = read(journal)
    clocks = trace["clock"]
    assert run["notebook"] == trace["notebook_sha256"]
    offset = 0
    missing_turns = []
    largest = {}
    read_durations = []
    for name in run["order"]:
        game = run["games"][name]
        turns = game["turns"]
        end = offset + len(turns)
        sides = {side: trace[side][offset:end] for side in ("gateway", "notebook")}
        result = join(dict(clocks=clocks, turns=turns, receipt=game["receipt"], agent=trace["agent"][name], **sides))
        assert result["missing"] == delivery["games"][name]["missing"]
        for i, row in enumerate(result["rows"]):
            stats = {}
            for span,(side,start,stop) in SPANS.items():
                stats[span] = scheduling(sides[side][i], start, stop, clocks[side]["pid"])
            for side in sides:
                read_durations.extend(b[1]-b[0] for b in sides[side][i]["scheduler"].values())
            item = dict(game=name, frame=row["frame"], tool=turns[i]["tool"], relay_ms=turns[i]["relay_ms"],
                        missed=row["missing_after"], intervals=row["milliseconds"], scheduler=stats)
            if row["missing_after"]:
                missing_turns.append(item)
            if name not in largest or item["relay_ms"] > largest[name]["relay_ms"]:
                largest[name] = item
        offset = end
    assert offset == len(trace["notebook"]) == len(trace["gateway"]) == delivery["delivered"]
    read_durations.sort()
    return dict(kernel=trace["kernel"], notebook=run["notebook"], turns=offset, scheduled=delivery["scheduled"],
                missing=delivery["scheduled"]-offset, reads=len(read_durations), read_p95_ms=milliseconds(read_durations[(95*len(read_durations)-1)//100]),
                read_max_ms=milliseconds(read_durations[-1]), gaps=missing_turns, slowest_by_game=largest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for field in ("benchmarks","circuit","journal"):
        parser.add_argument(field,type=Path)
    args = parser.parse_args()
    print(json.dumps(measure(args.benchmarks, args.circuit, args.journal), indent=2))
