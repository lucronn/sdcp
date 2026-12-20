"""Read the actual notebook registry on a host and verify the retained selection."""

import argparse
import json
import sys
from pathlib import Path


def collect(project, work, bench, host):
    sys.path.insert(0, str(bench / "growing-trail/long-games"))
    from check_selection import snapshot

    return snapshot(project, host, "block-rotation", work / "parent.ipynb")


def check():
    from records import BENCH, HERE, read

    results = read(HERE / "results.json")
    assert not results["initial_screen_passed"]
    previous = BENCH / "falling-blocks/placement/rotation/selected"
    selected = results["parent"]
    hosts = {}
    for name in ("mac", "linux"):
        record = read(HERE / (name + "-registry.json"))
        assert record == read(previous / (name + ".json"))
        assert (
            record["current"]
            == record["rebuilt"]
            == record["receipt"]["notebook"]
            == selected
        )
        assert record["receipt"]["host"] == name
        hosts[name] = record["target"]
    return {
        "active": selected,
        "candidate": results["candidate"],
        "promoted": False,
        "hosts": hosts,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--snapshot", nargs=4, metavar=("PROJECT", "WORK", "BENCHMARKS", "HOST")
    )
    args = parser.parse_args()
    if args.snapshot:
        project, work, bench, host = args.snapshot
        data = collect(Path(project), Path(work), Path(bench), host)
    else:
        data = check()
    print(json.dumps(data, indent=2))
