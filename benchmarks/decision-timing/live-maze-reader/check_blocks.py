"""Compare the paired allocator replays with the original gateway moves and scene readings."""
import json
from statistics import median
import sys

from check import HERE, read


def check():
    old = HERE.parent / "race-request-preparation"
    circuit = read(old / "linux-circuit.json.gz")
    expected = circuit["games"]["blarglike"]["turns"][:5]
    scenes = read(old / "opening-profile/timings.json.gz")["hosts"]["linux"]["reader"][0]["rows"]
    results = {}
    for host in ("mac", "linux"):
        pairs = read(HERE / (host + "-blocks.json.gz"))
        assert len(pairs) == 5
        settings = {}
        for i, pair in enumerate(pairs):
            assert [p["blocks"] for p in pair] == ([0, 2] if (i % 2 == 0) == (host == "mac") else [2, 0])
            for p in pair:
                n = p["blocks"]
                assert p["agent"] == circuit["agent"] and p["peak_bytes"] > 0
                assert 0 <= p["allocation"]["blocks_cached"] <= n
                assert p["allocation"]["reused_blocks"] > 0 if n else p["allocation"]["reused_blocks"] == 0
                assert p["block_bytes"] * n <= 32 * 1024 ** 2
                for row, src, scene in zip(p["rows"], expected, scenes, strict=True):
                    assert row["frame"] == src["frame"] == scene["frame"]
                    assert row["image"] == src["sha256"] == scene["image"] and row["action"] == src["action"]
                    assert row["cells"] == scene["cells"] and row["hud"] == scene["hud"]
                    assert row["cpu_ns"] > 0 and min(row["minor_faults"], row["major_faults"]) >= 0
                settings.setdefault(n, []).append(p)
        summary = {}
        for n, trials in settings.items():
            summary[str(n)] = dict(median_total_cpu_ns=median(sum(r["cpu_ns"] for r in t["rows"]) for t in trials),
                                   median_fifth_cpu_ns=median(t["rows"][4]["cpu_ns"] for t in trials),
                                   highest_peak_bytes=max(t["peak_bytes"] for t in trials),
                                   median_minor_faults=median(sum(r["minor_faults"] for r in t["rows"]) for t in trials),
                                   major_faults=sum(r["major_faults"] for t in trials for r in t["rows"]),
                                   median_reused_blocks=median(t["allocation"]["reused_blocks"] for t in trials))
        a, b = summary["0"], summary["2"]
        reduction = 1 - b["median_total_cpu_ns"] / a["median_total_cpu_ns"]
        growth = b["highest_peak_bytes"] - a["highest_peak_bytes"]
        results[host] = dict(settings=summary, total_cpu_reduction=reduction, peak_growth_bytes=growth,
                             passed=reduction >= .15 and b["median_fifth_cpu_ns"] <= a["median_fifth_cpu_ns"]
                             and growth <= 32 * 1024 ** 2)
    return dict(hosts=results, advance_to_live=all(r["passed"] for r in results.values()))


if __name__ == "__main__":
    result = check()
    if sys.argv[1:] == ["--print"]:
        print(json.dumps(result, indent=2))
    else:
        assert result == json.loads((HERE / "block-results.json").read_text())
        print("Rechecked all 100 opening decisions, scene readings and allocator selection thresholds.")
