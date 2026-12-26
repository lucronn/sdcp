"""Measure the moving prefix separately from the final identical victory pictures."""

import json
from pathlib import Path
from statistics import median
import subprocess
import sys
from time import thread_time_ns

from compare import ROLES, one


def segments(camera):
    rows = json.loads((camera / "pictures.json").read_bytes())
    last = len(rows) - 1
    while last and rows[last - 1]["image"] == rows[-1]["image"]:
        last -= 1
    assert rows[last]["seconds"] == 17.0 and len(rows) - last == 365
    return rows, last


def timed(package, kit, camera):
    modules = (
        package / "installed"
        if (package / "installed").exists()
        else package / "source"
    )
    sys.path[:0] = [str(modules), str(kit)]
    import agent

    rows, start = segments(camera)
    begin = rows[start]["frame"]
    measurements = []
    step = agent.Agent.step

    def record(actor, observation, tools):
        before = thread_time_ns()
        reply = step(actor, observation, tools)
        elapsed = thread_time_ns() - before
        measurements.append((observation.frame, elapsed))
        return reply

    agent.Agent.step = record
    report = one(package, kit, camera)
    assert [f for f, _ in measurements] == [r["frame"] for r in rows]
    report["moving_ms"] = sum(v for f, v in measurements if f < begin) / 1e6
    report["victory_ms"] = sum(v for f, v in measurements if f >= begin) / 1e6
    return report


def panel(previous, trial, kit, camera, out):
    out.mkdir(parents=True)
    rows, start = segments(camera)
    packages = {"previous": previous, "trial": trial}
    pairs = []
    for i in range(6):
        pair = {}
        for role in ROLES if i % 2 == 0 else ROLES[::-1]:
            pair[role] = json.loads(
                subprocess.check_output(
                    [sys.executable, __file__, packages[role], kit, camera]
                )
            )
        assert pair["previous"]["response_digest"] == pair["trial"]["response_digest"]
        assert (
            pair["previous"]["matches_live"]
            == pair["trial"]["matches_live"]
            == len(rows)
        )
        pairs.append(pair)
    medians = {
        role: {
            section: median(row[role][section] for row in pairs)
            for section in ("moving_ms", "victory_ms")
        }
        for role in ROLES
    }
    data = dict(
        first_still_frame=rows[start]["frame"],
        first_still_second=rows[start]["seconds"],
        last_second=rows[-1]["seconds"],
        picture=rows[-1]["image"],
        moving_turns=start,
        victory_turns=len(rows) - start,
        medians=medians,
        six_pairs=pairs,
    )
    (out / "result.json").write_text(json.dumps(data, indent=2) + "\n")


if __name__ == "__main__":
    print(json.dumps(timed(*(Path(p).resolve() for p in sys.argv[1:]))))
