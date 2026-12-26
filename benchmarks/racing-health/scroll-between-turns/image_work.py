"""Count native image reads in the road-speed helper on the original control inputs."""

from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
from unittest.mock import patch
import json
import subprocess
import sys

from forecast import observations
from run import HERE, ROLES, read, save


def count_images(root, case, role):
    source, kit = root / role, root / "kit"
    sys.path[:0] = [str(source), str(kit)]
    import agent

    measure = agent.recent_road_speed
    locate = agent.previous_road_marks
    reads = Counter()
    checks = Counter()
    by_request = Counter()

    def seen(obs, *args, **kwargs):
        kind = "new_two_interval_check" if kwargs.get("require_two_intervals") else "existing_check"
        checks[kind] += 1
        earlier = [jpeg for _, jpeg in obs.frames[-3:-1]]
        count = 0

        def locate_earlier(jpeg, expected_size):
            nonlocal count
            if jpeg not in earlier:
                raise ValueError(
                    "Road-speed helper requested an image outside the two supplied earlier frames"
                )
            count += 1
            return locate(jpeg, expected_size)

        with patch.object(agent, "previous_road_marks", locate_earlier):
            result = measure(obs, *args, **kwargs)
        if count > 2:
            raise ValueError("The helper read more than two earlier pictures")
        reads[kind] += count
        by_request[kind, count] += 1
        return result

    with patch.object(agent, "recent_road_speed", seen):
        trace = observations(root / (case + "-release"), source, kit, role)
    return dict(
        role=role,
        requests=len(trace),
        checks=dict(checks),
        earlier_image_reads=dict(reads),
        reads_per_check={kind: {str(k): by_request[kind, k] for k in range(3)} for kind in checks},
    )


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=lambda s: Path(s).resolve())
    cli.add_argument("case", choices=read(HERE / "courses.json"))
    cli.add_argument("--role", choices=ROLES)
    cli.add_argument("--output", type=Path)
    args = cli.parse_args()
    if args.role:
        print(json.dumps(count_images(args.root, args.case, args.role)))
    else:
        counts = {}
        for role in ROLES:
            raw = subprocess.check_output([sys.executable, __file__, args.root, args.case, "--role", role])
            counts[role] = json.loads(raw.splitlines()[-1])
        if args.output:
            save(args.output, counts)
        print(json.dumps(counts))
