"""Reconcile the fresh board using physical receipts, board pixels and the game's counter."""

import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from check_external import inspect, read_status


def read(path):
    return json.loads(path.read_bytes())


def counters(native):
    folder = HERE / "fresh-random"
    return {
        part: read_status(folder / ("status-" + part + ".png"), native)
        for part in ("before", "after")
    }


def verify():
    spec = read(HERE / "fresh.json")
    ids = read(HERE / "identity.json")
    name, board, role = spec["games"][0]
    assert spec["roles"]["agent_sha256"] == ids["agent"]
    assert spec["roles"][role] == dict(
        notebook_sha256=ids["candidate"], module_sha256=ids["module"]
    )
    assert (name, board, role) == ("fresh-random", "5x5r#561239", "guarded")
    return inspect(HERE / name, board, role, read(HERE / "counter.json"), spec)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--read-counters", action="store_true")
    p.add_argument("--native-reader", type=Path)
    args = p.parse_args()
    print(
        json.dumps(
            counters(args.native_reader) if args.read_counters else verify(), indent=2
        )
    )
