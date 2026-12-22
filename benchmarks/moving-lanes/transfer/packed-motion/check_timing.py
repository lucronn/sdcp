"""Recalculate the comparison from the five CPU samples and the matching shift receipts."""
from argparse import ArgumentParser
import json
from pathlib import Path
from statistics import median

from compare_motion import GAMES, PINS


def check(timing, shifts, reference):
    assert set(shifts) == set(timing["games"]) == set(reference) == set(GAMES)
    assert timing["notebooks"] == PINS and shifts == reference
    results = {}
    for name in GAMES:
        calls = shifts[name]
        number = calls["controls"]["turns"]
        assert calls["controls"]["matching"] == number and number > 0
        assert calls["matching_calls"] == sum(calls["shifts"].values()) > 0
        report = timing["games"][name]
        samples = report["samples"]
        assert set(samples) == {"earlier", "revised"}
        for rows in samples.values():
            assert len(rows) == 5
            for row in rows:
                assert row["controls"] == calls["controls"] and row["camera_sha256"] == calls["camera_sha256"]
        cpu = {role: median(row["cpu_ms"] for row in rows) for role, rows in samples.items()}
        tail = {role: median(row["p95_ms"] for row in rows) for role, rows in samples.items()}
        reduction = 1 - cpu["revised"] / cpu["earlier"]
        assert report["median_cpu_ms"] == cpu and report["median_p95_ms"] == tail
        assert report["reduction"] == reduction and report["original_controls"] == number
        passed = reduction >= .15 and tail["revised"] <= 1.05*tail["earlier"]
        assert passed == report["passed"]
        results[name] = {"reduction": reduction, "p95_ms": tail, "controls": number,
                         "matching_shifts": calls["matching_calls"], "passed": passed}
    passed = all(r["passed"] for r in results.values())
    assert passed == timing["passed"]
    return {"games": results, "passed": passed}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("timing", "shifts", "reference"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    result = check(*(json.loads(path.read_bytes()) for path in (args.timing, args.shifts, args.reference)))
    print(json.dumps(result, indent=2))
