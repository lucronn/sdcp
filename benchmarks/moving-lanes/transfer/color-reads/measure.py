"""Time the ordinary participant and verify its exact live controls on three fixed cameras."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np
from PIL import __version__ as pillow_version

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "multiple-frogs"))
from replay import replay

GAMES = ("edge-1-march", "edge-1-may", "edge-1-june")
NOTEBOOKS = {
    "earlier": "9befac134ffb5cf658265b05e233ef5590b886810c30110ee5ca27d234789828",
    "revised": "a28f3816a32aeffb8f4df69e6a57dfb7ce159c282cb149606893da04fbcf6fd8",
}


def sample(source, kit, camera):
    times = []
    controls = replay(source, kit, camera, decision_times=times)
    assert len(times) == controls["turns"]
    return {"cpu_ms": sum(times) / 1e6, "p95_ms": float(np.percentile(times, 95)) / 1e6,
            "controls": controls, "camera_sha256": sha256((camera / "pictures.json").read_bytes()).hexdigest()}


def compare(sources, kit, games):
    with TemporaryDirectory() as tmp:
        notebook = Path(tmp) / "contest.ipynb"
        for role, path in sources.items():
            subprocess.run([sys.executable, "build_submission.py", notebook], cwd=path, check=True)
            assert sha256(notebook.read_bytes()).hexdigest() == NOTEBOOKS[role]
    records = {name: {"earlier": [], "revised": []} for name in GAMES}
    for pair in range(5):
        for role in (("earlier", "revised") if pair % 2 == 0 else ("revised", "earlier")):
            payload = subprocess.check_output([sys.executable, __file__, sources[role], kit, games, "--worker"])
            for name, record in json.loads(payload).items():
                records[name][role].append(record)
            print(f"Finished pair {pair + 1}, {role}", file=sys.stderr, flush=True)
    result = {}
    for name, roles in records.items():
        cpu = {role: median(r["cpu_ms"] for r in runs) for role, runs in roles.items()}
        p95 = {role: median(r["p95_ms"] for r in runs) for role, runs in roles.items()}
        reduction = 1 - cpu["revised"] / cpu["earlier"]
        controls = all(r["controls"]["matching"] == r["controls"]["turns"] == 449
                       for runs in roles.values() for r in runs)
        assert len({r["camera_sha256"] for runs in roles.values() for r in runs}) == 1
        result[name] = {"median_total_cpu_ms": cpu, "median_p95_cpu_ms": p95, "reduction": reduction,
                        "matches_original_controls": controls, "runs": roles,
                        "passed": controls and reduction >= .15 and p95["revised"] <= 1.05 * p95["earlier"]}
    return {"notebooks": NOTEBOOKS, "clock": "thread_time_ns inside Agent.step", "python": platform.python_version(),
            "numpy": np.__version__, "pillow": pillow_version, "platform": platform.platform(),
            "games": result, "passed": all(game["passed"] for game in result.values())}


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("source", "kit", "games"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--candidate", type=Path)
    parser.add_argument("--worker", action="store_true")
    args = parser.parse_args()
    if args.worker:
        result = {game: sample(args.source.resolve(), args.kit.resolve(), args.games / game) for game in GAMES}
    else:
        if not args.candidate:
            parser.error("--candidate is required for a comparison")
        result = compare({"earlier": args.source.resolve(), "revised": args.candidate.resolve()},
                         args.kit.resolve(), args.games.resolve())
    print(json.dumps(result, indent=2))
