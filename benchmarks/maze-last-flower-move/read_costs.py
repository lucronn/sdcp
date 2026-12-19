"""Summarize nested current-thread CPU measurements on the same original controls."""
import gzip
import json
from pathlib import Path
from statistics import median
import sys

from bench import digest

HERE = Path(__file__).resolve().parent


def summarize(host):
    recordings = json.loads(gzip.decompress((HERE / (host + "-stage-costs.json.gz")).read_bytes()))
    capture = json.loads(gzip.decompress((HERE / "capture.json.gz").read_bytes()))["navigator"]
    parent = json.loads((HERE / "identity.json").read_bytes())["parent"]
    action_hash = digest([r["returned"] for r in capture])
    assert len(recordings) == 3
    names = ("step", "dungeon_scene", "read_rgb_source", "normalize", "read_hud", "read_tiles", "rescue_flower")
    rescue = sum(len(r["rescue"]) for r in capture)
    for row in recordings:
        assert row["notebook"] == parent and row["actions_sha256"] == action_hash
        times = row["thread_cpu_ns"]
        assert set(times) == set(names)
        assert len(times["step"]) == len(capture) and len(times["rescue_flower"]) == rescue
        assert all(n > 0 for samples in times.values() for n in samples)
        for name in ("read_rgb_source", "normalize", "read_hud", "read_tiles"):
            assert len(times[name]) == len(times["dungeon_scene"])
        for i, scene in enumerate(times["dungeon_scene"]):
            assert scene >= sum(times[n][i] for n in ("normalize","read_rgb_source","read_hud","read_tiles"))
        assert sum(times["step"]) >= sum(times["dungeon_scene"]) + sum(times["rescue_flower"])
    summary = {}
    for name in names:
        fractions = [sum(row["thread_cpu_ns"][name]) / sum(row["thread_cpu_ns"]["step"]) for row in recordings]
        counts = {len(row["thread_cpu_ns"][name]) for row in recordings}
        assert len(counts) == 1
        summary[name] = dict(calls=counts.pop(), median_percent_of_navigator_cpu=round(100 * median(fractions), 2))
    return dict(host=host, runs=len(recordings), stages=summary)


if __name__ == "__main__":
    print(json.dumps(summarize(sys.argv[1]), indent=2))
