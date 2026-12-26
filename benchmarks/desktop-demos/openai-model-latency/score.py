"""Recompute the published model selection from individual, redacted timing records."""
import json
from pathlib import Path
from statistics import mean, median


def rank(rows):
    groups = {}
    for row in rows:
        if row["round"] > 0:
            groups.setdefault((row["model"], row["tier"]), []).append(row)
    rankings = []
    for profile, samples in groups.items():
        if any(not r["valid"] for r in samples):
            continue
        cases = {r.get("case", "read") for r in samples}
        if any({r["round"] for r in samples if r.get("case", "read") == case} != {1, 2, 3, 4}
               or sum(r.get("case", "read") == case for r in samples) != 4 for case in cases):
            raise ValueError(f"Incomplete repeat comparison for {profile}")
        score = mean(median(r["ms"] for r in samples if r.get("case", "read") == case)
                     for case in sorted(cases))
        rankings.append((score, *profile))
    return sorted(rankings)


def main():
    report = json.loads(Path(__file__).with_name("results.json").read_bytes())
    measurements = report["measurements"]
    for batch, rows in measurements.items():
        computed = rank(rows)
        published = report["rankings"][batch]["final"]
        assert len(computed) == len(published)
        for (ms, model, tier), entry in zip(computed, published):
            assert (model, tier) == tuple(entry[1:3]) and abs(ms - entry[0]) < 0.01
        print(f"{batch}: {computed[0][1]} / {computed[0][2]}, {computed[0][0]:,.2f} ms")
    for model, cohort in report["vps_pooled"].items():
        samples = [r for batch, rows in measurements.items() if batch.startswith("vps") for r in rows
                   if r["round"] and (r["model"], r["tier"]) == (model, cohort["tier"])]
        assert all(r["valid"] and r["correct"] for r in samples)
        assert len(samples) == cohort["n"] and round(median(r["ms"] for r in samples), 2) == cohort["median_ms"]
    print("All reported rankings and pooled VPS medians match.")


if __name__ == "__main__":
    main()
