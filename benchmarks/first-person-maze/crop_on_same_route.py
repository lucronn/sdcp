"""Time one maze notebook on one recording, with and without its bounded floor reader."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys

from floor_range_timing import audit, sample


def measure(source, notebook, kit, camera):
    pin = sha256(notebook.read_bytes()).hexdigest()
    cells = {cell["id"]: "".join(cell["source"]) for cell in json.loads(notebook.read_bytes())["cells"]}
    for name in ("agent", "corridor"):
        assert cells[name] == f"%%writefile {name}.py\n" + (source / (name + ".py")).read_text()
    checks = audit(source, source, kit, camera)
    pairs = {"full": [], "crop": []}
    for index in range(5):
        order = ("full", "crop") if index % 2 == 0 else ("crop", "full")
        for mode in order:
            command = [sys.executable, __file__, source, notebook, kit, camera, "--sample", mode]
            result = json.loads(subprocess.check_output(command))
            assert result["controls"] == checks["decisions"]
            pairs[mode].append(result)
    assert len({row["camera_sha256"] for group in pairs.values() for row in group}) == 1
    cpu = {mode: median(row["cpu_ms"] for row in runs) for mode, runs in pairs.items()}
    tail = {mode: median(row["p95_ms"] for row in runs) for mode, runs in pairs.items()}
    reduction = 1 - cpu["crop"] / cpu["full"]
    return {"notebook": pin, "recorded_notebook": json.loads((camera / "practice.json").read_bytes())["notebook_sha256"],
            "host": platform.platform(), "python": platform.python_version(), "camera": camera.name,
            "clock": "thread_time_ns inside Agent.step", "audit": checks, "samples": pairs,
            "median_cpu_ms": cpu, "median_p95_ms": tail, "cpu_reduction_fraction": reduction,
            "passed": reduction >= .10 and tail["crop"] <= 1.05 * tail["full"]}


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("source", "notebook", "kit", "camera"):
        parser.add_argument(name, type=lambda s: Path(s).resolve())
    parser.add_argument("--sample", choices=("full", "crop"))
    args = parser.parse_args()
    if args.sample:
        sys.path[:0] = [str(args.source), str(args.kit)]
        import agent
        if args.sample == "full":
            # Exercise the navigator's ordinary full-thumbnail fallback.
            agent.game_thumbnail_region = None
        result = sample(args.source, args.kit, args.camera)
    else:
        result = measure(args.source, args.notebook, args.kit, args.camera)
    print(json.dumps(result, indent=2))
