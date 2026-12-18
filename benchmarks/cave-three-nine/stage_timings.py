"""Reconcile recorded request construction, RPC and participant times at each decision."""
import gzip
import json
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent


def stages(path, *, expected):
    rows = json.loads(gzip.decompress(path.read_bytes()))
    assert len(rows) == expected
    assert len({(r["game"], r["frame"]) for r in rows}) == expected
    residual = []
    for r in rows:
        measured_ns = r["request_wall_ns"] + r["between_ns"] + r["rpc_wall_ns"]
        difference = r["relay_ms"] - measured_ns / 1e6
        assert difference >= -0.001
        assert r["agent_wall_ns"] <= r["rpc_wall_ns"]
        residual.append(difference)
    slowest = max(rows, key=lambda r: r["relay_ms"])
    slow_request = max(rows, key=lambda r: r["request_wall_ns"])
    slow_rpc = max(rows, key=lambda r: r["rpc_wall_ns"])
    columns = {}
    for key in ("request_wall_ns", "rpc_wall_ns", "agent_wall_ns"):
        values = sorted(r[key] / 1e6 for r in rows)
        columns[key.removesuffix("_ns") + "_ms"] = dict(
            median=round(median(values), 3), p95=round(values[int(.95 * len(values))], 3),
            maximum=round(values[-1], 3))
    return dict(decisions=len(rows), timing=columns, maximum_unmeasured_ms=round(max(residual), 3),
                slowest_request=dict(game=slow_request["game"],frame=slow_request["frame"],
                                     wall_ms=round(slow_request["request_wall_ns"]/1e6,3),
                                     thread_cpu_ms=round(slow_request["request_cpu_ns"]/1e6,3)),
                slowest_rpc=dict(game=slow_rpc["game"],frame=slow_rpc["frame"],
                                 wall_ms=round(slow_rpc["rpc_wall_ns"]/1e6,3),
                                 agent_wall_ms=round(slow_rpc["agent_wall_ns"]/1e6,3)),
                slowest=dict(game=slowest["game"], frame=slowest["frame"], move=slowest["move"],
                             relay_ms=slowest["relay_ms"], agent_ms=round(slowest["agent_wall_ns"] / 1e6, 3),
                             request_ms=round(slowest["request_wall_ns"] / 1e6, 3),
                             rpc_ms=round(slowest["rpc_wall_ns"] / 1e6, 3)))


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--circuit", action="store_true", help="Include timings for a complete four-game Linux circuit")
    runs = [("mac-relay", 299), ("linux-baseline-relay", 299)]
    if parser.parse_args().circuit:
        runs.append(("linux-circuit-relay", 596))
    for name, count in runs:
        print(name, json.dumps(stages(HERE / (name + ".json.gz"), expected=count), indent=2))
