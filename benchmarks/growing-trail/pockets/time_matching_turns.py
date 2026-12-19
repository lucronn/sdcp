"""Compare gateway latency only on identical pictures and replies before paths separate."""

import json
from statistics import median

from verify_openings import HERE, contents


def summary(values):
    ordered = sorted(values)
    return dict(
        median_ms=round(median(ordered), 3),
        p95_ms=ordered[(len(ordered) * 95 + 99) // 100 - 1],
    )


def check():
    changes = json.loads((HERE / "changes.json").read_bytes())
    result = {}
    for layout, evidence in changes.items():
        sources = {
            role: contents(HERE / f"{role}-{layout}.tar.xz")
            for role in ("control", "trial")
        }
        rows = {
            r: {
                v["frame"]: v
                for v in map(json.loads, source["turns.jsonl"].splitlines())
            }
            for r, source in sources.items()
        }
        cutoff = evidence["first_move_difference"]
        times = {role: [] for role in rows}
        for tick in range(4, cutoff, 4):
            if not all(tick in records for records in rows.values()):
                continue
            a, b = (rows[k][tick] for k in ("control", "trial"))
            assert all(a[n] == b[n] for n in ("image_sha256", "tool", "params"))
            for label, record in (("control", a), ("trial", b)):
                times[label].append(record["relay_ms"])
        assert len(times["trial"]) == evidence["identical_prefix"]
        delta = [b - a for a, b in zip(times["control"], times["trial"], strict=True)]
        result[layout] = dict(
            identical_turns=len(delta),
            control=summary(times["control"]),
            trial=summary(times["trial"]),
            median_paired_difference_ms=round(median(delta), 3),
        )
    return result


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
