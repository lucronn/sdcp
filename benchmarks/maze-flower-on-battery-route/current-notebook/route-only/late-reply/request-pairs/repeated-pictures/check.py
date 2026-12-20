"""Verify paired timings, installation decisions and the fresh July games."""

from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from statistics import median
import re
import tarfile

import polars as pl

HERE = Path(__file__).resolve().parent
BOOK = "f19c42c1d3eff8984ef680569f0da0e6548f3e8a57d96862e923ef924764d734"


def read(path):
    return json.loads(path.read_bytes())


def main():
    digest = sha256((HERE / "practice_maze_picture.py").read_bytes()).hexdigest()
    results = {}
    readings = []
    for host in ("mac", "linux"):
        r = read(HERE / (host + "-reader.json"))
        assert r["host"] == host and r["reader_sha256"] == digest
        assert [
            r[k] for k in ("frames", "distinct", "adjacent", "eligibility_decodes")
        ] == [149, 125, 24, 12]
        assert set(r["readings"]) == {"hud_only", "motion"} and all(
            len(v) == 64 for v in r["readings"].values()
        )
        readings.append(r["readings"])
        assert len(r["pairs_ns"]) == 7 and all(
            set(pair) == {"old", "trial"} and min(pair.values()) > 0
            for pair in r["pairs_ns"]
        )
        med = {k: median(p[k] for p in r["pairs_ns"]) for k in ("old", "trial")}
        assert (
            med == r["median_cpu_ns"]
            and (med["trial"] <= 0.92 * med["old"]) == r["pass_threshold"]
        )
        results[host] = dict(
            old_ms=round(med["old"] / 1e6, 3),
            trial_ms=round(med["trial"] / 1e6, 3),
            reduction_pct=round(100 * (1 - med["trial"] / med["old"]), 3),
            passed=r["pass_threshold"],
            faster_pairs=sum(p["trial"] < p["old"] for p in r["pairs_ns"]),
        )
        assert results[host]["reduction_pct"] == r["cpu_reduction_pct"]
    assert readings[0] == readings[1]
    installed = all(r["passed"] for r in results.values())
    if installed:
        for host in results:
            with tarfile.open(HERE / (host + "-installed.tar.gz")) as archive:

                def raw(name):
                    return archive.extractfile(name).read()

                def data(name):
                    return json.loads(raw(name))

                install = data("install.json")
                assert install["helper"] == digest and install["selected"] == BOOK
                assert (
                    install["host"] == host and install["previous"] != install["runner"]
                )
                assert (
                    install["tests"]
                    == sha256(
                        (HERE / "test_practice_maze_picture.py").read_bytes()
                    ).hexdigest()
                )
                tests = raw("suite.log").decode()
                match = re.search(r"^Ran (\d+) tests in [\d.]+s\n\nOK\s*$", tests, re.M)
                assert match and int(match[1]) >= 303
                e = data("game/practice.json")
                (official,) = data("game/gga_run_details.json")["per_game_results"]
                assert (
                    official["status"] == "ok"
                    and official["game_id"] == e["game"] == "blarglike"
                )
                assert (
                    e["game_s"] == 30
                    and e["practice_date"] == "2026-07-23"
                    and e["notebook_sha256"] == BOOK
                )
                assert pl.read_parquet(
                    BytesIO(raw("game/submission.parquet"))
                ).to_dicts() == [e["gateway_row"]]
                turns = [
                    json.loads(line) for line in raw("game/turns.jsonl").splitlines()
                ]
                assert len(turns) == official["steps"] == e["steps"] and any(
                    "maze_tiles" in t for t in turns
                )
                assert all(t["fps"] == 20 and t["grid_frames"] == 4 for t in turns)
                frames = [t["frame"] for t in turns]
                assert len(set(frames)) == len(turns) and frames == sorted(frames)
                missing = sorted(set(range(4, 600, 4)) - set(frames))
                assert set(frames) <= set(range(4, 600, 4))
                assert (
                    sum(bool(t.get("agent_error")) for t in turns) == e["agent_errors"]
                )
                results[host].update(
                    tests=int(match[1]),
                    turns=len(turns),
                    missing_frames=missing,
                    errors=e["agent_errors"],
                    refused=e["refused"],
                    dropped=e["dropped"],
                    pictured_peak=(e.get("displayed_peak") or {}).get("score"),
                )
    return dict(installed=installed, hosts=results)


if __name__ == "__main__":
    print(json.dumps(main(), indent=2))
