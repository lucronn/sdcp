"""Measure whether a local judge orders matched policies the same way as Kaggle CPU."""
import argparse
from collections import Counter, defaultdict
from itertools import combinations
import json
import math
from pathlib import Path
import re


HOSTS = ("mac", "linux", "kaggle_cpu")


def finite_number(value):
    return type(value) in (int, float) and math.isfinite(value)


def measure(rows):
    groups = defaultdict(dict)
    for row in rows:
        key = row["registration"], row["game"], row["seed"]
        slot = row["host"], row["arm"]
        if (row["host"] not in HOSTS or slot in groups[key] or not row["arm"] or not row["game"]
                or type(row["seed"]) is not int or row["direction"] not in ("maximize", "minimize")
                or not finite_number(row["raw"]) or not finite_number(row["seconds"]) or row["seconds"] <= 0
                or not all(re.fullmatch(r"[0-9a-f]{64}", row[k]) for k in ("registration", "source"))):
            raise ValueError(f"Invalid or duplicated observation for {key} {slot}")
        groups[key][slot] = row
    if not groups:
        raise ValueError("No matched episodes supplied")
    totals = {host: Counter() for host in HOSTS[:-1]}
    comparisons = []
    for (pin, game, seed), group in sorted(groups.items()):
        arms = sorted({arm for _, arm in group})
        clocks = {(row["seconds"], row["direction"]) for row in group.values()}
        if (len(arms) < 2 or len(clocks) != 1
                or set(group) != {(host, arm) for host in HOSTS for arm in arms}):
            raise ValueError(f"Incomplete players, hosts or clocks at {game}/{seed}")
        seconds, direction = clocks.pop()
        for arm in arms:
            if len({group[host, arm]["source"] for host in HOSTS}) != 1:
                raise ValueError(f"Different {arm} players at {game}/{seed}")
            for host, counts in totals.items():
                counts["scored_episodes"] += 1
                counts["identical_raw_scores"] += group[host, arm]["raw"] == group["kaggle_cpu", arm]["raw"]
        for first, second in combinations(arms, 2):
            diff = {host: group[host, second]["raw"] - group[host, first]["raw"] for host in HOSTS}
            ordering = {host: ((gain > 0) - (gain < 0)) * (1 if direction == "maximize" else -1)
                        for host, gain in diff.items()}
            kaggle = ordering["kaggle_cpu"]
            comparisons.append(dict(registration=pin, game=game, seed=seed, seconds=seconds,
                                    first=first, second=second, raw_second_minus_first=diff))
            for host, counts in totals.items():
                local = ordering[host]
                counts["paired_comparisons"] += 1
                counts["matching_outcomes"] += local == kaggle
                counts["kaggle_decisive"] += bool(kaggle)
                counts["matched_decisive"] += bool(kaggle and local == kaggle)
                counts["local_tie_on_kaggle_difference"] += bool(kaggle and local == 0)
                counts["opposite_winner"] += kaggle * local == -1
                counts["local_difference_on_kaggle_tie"] += bool(local and kaggle == 0)
                counts["both_tied"] += local == kaggle == 0
    return dict(titles=sorted({game for _, game, _ in groups}), conditions=len(groups),
                totals=totals, comparisons=comparisons)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("episodes", type=Path)
    args = parser.parse_args()
    result = measure(json.loads(args.episodes.read_bytes())["episodes"])
    print(json.dumps(result, indent=2, allow_nan=False))
