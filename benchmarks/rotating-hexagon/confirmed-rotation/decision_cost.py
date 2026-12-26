"""Time full agent decisions on the identical June pictures up to and including the first change."""

import argparse
import json
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
from time import thread_time_ns

from original import HERE, read, replay_one, save


def sample(folder, source, kit, role):
    sys.path[:0] = [str(source), str(kit)]
    import agent

    step = agent.Agent.step
    times = []
    limit = read(HERE / "original.json")["trial"]["frame"]

    def timed(player, obs, catalog):
        if obs.frame > limit:
            return step(player, obs, catalog)
        start = thread_time_ns()
        value = step(player, obs, catalog)
        times.append(thread_time_ns() - start)
        return value

    agent.Agent.step = timed
    result = replay_one(folder, source, kit, role)
    check = read(HERE / "original.json")[role]
    assert result == check and len(times) == limit // 4
    return dict(
        prefix_ns=sum(times), changed_decision_ns=times[-1], decisions=len(times)
    )


def measure(folder, release, trial, kit):
    roles = {"release": release, "trial": trial}
    rows = []
    # Counterbalance order on the same CPU. Each child gets a new player and process.
    for sequence in range(8):
        order = list(roles) if sequence % 2 == 0 else list(reversed(roles))
        row = {}
        for role in order:
            output = subprocess.check_output(
                [sys.executable, __file__, "sample", folder, roles[role], kit, role]
            )
            row[role] = json.loads(output)
        rows.append(row)
    medians = {}
    for role in roles:
        values = [r[role] for r in rows]
        medians[role] = dict(
            ms_per_decision=round(
                median(v["prefix_ns"] / v["decisions"] for v in values) / 1e6, 3
            ),
            changed_decision_ms=round(
                median(v["changed_decision_ns"] for v in values) / 1e6, 3
            ),
        )
    return dict(
        host=platform.system(),
        arch=platform.machine(),
        python=platform.python_version(),
        clock="thread_time_ns around the full Agent.step call",
        first_frame=4,
        last_frame=read(HERE / "original.json")["trial"]["frame"],
        medians=medians,
        pairs=rows,
    )


if __name__ == "__main__":
    if sys.argv[1] == "sample":
        print(json.dumps(sample(*map(Path, sys.argv[2:5]), sys.argv[5])))
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        for name in ("camera", "release", "trial", "kit"):
            parser.add_argument(name, type=Path)
        args = parser.parse_args()
        data = measure(args.camera, args.release, args.trial, args.kit)
        save(HERE / "decision-cost.json", data)
        print(data["medians"])
