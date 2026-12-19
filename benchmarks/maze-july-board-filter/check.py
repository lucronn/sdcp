"""Rejoin the frozen build, original July observations and all seven timed pairs."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
CAPTURE = HERE.parent / "maze-last-flower-move"
sys.path.insert(0, str(CAPTURE))
from bench import digest


def read(path):
    data = path.read_bytes()
    return json.loads(gzip.decompress(data) if path.suffix == ".gz" else data)


def check(host):
    ids = read(HERE / "identity.json")
    original = read(CAPTURE / "identity.json")
    assert (ids["parent"], ids["parent_agent"]) == (original["parent"], original["parent_agent"])
    assert ids["filter_patch"] == sha256((HERE.parent / "maze-exact-reuse/candidate.patch").read_bytes()).hexdigest()
    previous_filter = read(HERE.parent / "maze-exact-reuse/selected-notebook/identity.json")
    for name in ("jpeg_rows.c", "jpeg_rows.py"):
        for stage in ("previous_sources", "candidate_sources"):
            assert ids[stage][name] == previous_filter[stage][name]
    assert ids["candidate_agent"] == ids["candidate_sources"]["agent.py"]
    capture = read(CAPTURE / "capture.json.gz")
    obs, turns, practice = capture["navigator"], capture["turns"], capture["practice"]
    assert practice["notebook_sha256"] == ids["parent"] and practice["steps"] == len(obs) == len(turns) == 149
    assert capture["official"][0]["status"] == "ok"
    optics = read(HERE / (host + "-optics.json.gz"))
    assert optics["observations"] == len(obs) and optics["unique_pictures"] == len({r["image"] for r in obs})
    for row, turn, image in zip(obs, turns, optics["rows"], strict=True):
        assert row["frame"] == turn["frame"] == image["frame"]
        assert row["image"] == turn["image_sha256"] == image["sha256"]
        assert (row["returned"]["tool"], row["returned"]["params"]) == (turn["tool"], turn["params"])
        assert len(bytes.fromhex(image["board"])) == len(bytes.fromhex(image["levels"])) == 32
    assert len(optics["synthetic"]) == 12 and len(optics["formats"]) == 5
    expected_action_hash = digest([r["returned"] for r in obs])
    report = read(HERE / (host + "-pairs.json"))
    assert report["host"] == host and len(report["pairs"]) == 7
    for index, pair in enumerate(report["pairs"]):
        order = ["candidate", "parent"] if index % 2 == 0 else ["parent", "candidate"]
        assert pair["order"] == order and set(pair["readings"]) == set(order)
        for result in pair["readings"].values():
            assert result["calls"] == len(turns) and result["sha256"] == expected_action_hash
            assert result["cpu_ns"] > 0 and result["elapsed_ns"] > 0
    changes = {}
    times = {}
    for clock in ("cpu_ns", "elapsed_ns"):
        ratios = [p["readings"]["candidate"][clock] / p["readings"]["parent"][clock] for p in report["pairs"]]
        changes[clock] = median(ratios)
        times[clock] = {role: round(median(p["readings"][role][clock] for p in report["pairs"]) / 1e6, 3)
                        for role in ("parent", "candidate")}
    suite = (HERE / (host + "-suite.log")).read_text()
    match = re.search(r"Ran (\d+) tests? in [\d.]+s\s+OK\s*\Z", suite)
    assert match and "(skipped=" not in suite and "(failures=" not in suite
    return dict(host=host, controls=len(turns), pictures=optics["unique_pictures"], tile_observations=len(turns)*600,
                actions_sha256=expected_action_hash, cache_cases=len(optics["synthetic"]), formats=len(optics["formats"]),
                tests=int(match.group(1)), median_milliseconds=times,
                paired_percent_change={k: round(100*(r-1), 2) for k,r in changes.items()},
                passed_cpu_target=changes["cpu_ns"] <= 0.85)


if __name__ == "__main__":
    print(json.dumps(check(sys.argv[1]), indent=2))
