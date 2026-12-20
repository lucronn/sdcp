"""Recompute the two-host release checks from the published evidence."""
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
import re
from statistics import median

from check import HERE, PARENT_RUNS, mouse, stock


def read(path):
    return json.loads(path.read_bytes())


def timing(host, ids):
    report = read(HERE / host / "timing.json")
    assert (report["parent"], report["candidate"]) == (ids["parent"], ids["candidate"])
    assert report["host"] == {"mac": "Darwin", "linux": "Linux"}[host]
    assert report["boundary_cases_per_backend"] >= 200
    assert set(report["games"]) == {"trial-a", "trial-b", "trial-mouse"}
    for name, game in report["games"].items():
        archive = PARENT_RUNS / host / (name + ".tar.xz")
        assert sha256(archive.read_bytes()).hexdigest() == game["archive_sha256"]
        assert game["decisions"] == 149 and game["delivered_images"] == 596
        assert game["outlines_checked"] == 4 * game["unique_pictures"] > 0
        samples = game["samples"]
        assert [(s["repeat"], s["turn"]) for s in samples] == [
            (r, t) for r in range(2) for t in range(1, 150)]
        for s in samples:
            assert s["frame"] == 4 * s["turn"]
            assert s["first"] == ("parent" if (s["repeat"] + s["turn"] - 1) % 2 == 0 else "candidate")
        for role in ("parent", "candidate"):
            for clock in ("cpu_ns", "wall_ns"):
                v = sorted(s[role][clock] for s in samples if s["turn"] >= 22)
                assert len(v) == 256 and v[0] > 0
                expected = {"median_ms": median(v)/1e6, "p95_ms": v[ceil(.95*len(v))-1]/1e6}
                assert expected == game["timings"][role][clock]
        old, new = [game["timings"][role]["cpu_ns"] for role in ("parent", "candidate")]
        assert 2*new["median_ms"] <= old["median_ms"]
        assert new["p95_ms"] <= .70*old["p95_ms"]
    return True


def decide():
    ids = read(HERE / "identity.json")
    criteria, hosts = {}, {}
    for host in ("mac", "linux"):
        folder = HERE / host
        criteria[host + "_outlines_and_decisions"] = timing(host, ids)
        live = mouse(host, folder / "mouse.tar.xz")
        public = stock(host, folder / "stock.tar.xz")
        assert live == read(folder / "mouse.json") and public == read(folder / "stock.json")
        criteria[host + "_live_mouse_game"] = live["passed"]
        criteria[host + "_public_games"] = public["passed"]
        suite = (folder / "tests.log").read_text()
        tests = int(re.search(r"^Ran (\d+) tests? in ", suite, re.M)[1])
        criteria[host + "_project_suite"] = tests >= 374 and suite.rstrip().endswith("\nOK")
        hosts[host] = {"tests": tests, "all_game_turns": [596, sum(g["turns"] for g in public["games"].values())]}
    return {"parent": ids["parent"], "candidate": ids["candidate"], "criteria": criteria,
            "selection_supported": all(criteria.values()), "hosts": hosts}


if __name__ == "__main__":
    decision = decide()
    print(json.dumps(decision, indent=2))
    raise SystemExit(0 if decision["selection_supported"] else 1)
