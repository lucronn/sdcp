"""Time complete decisions on the three first recordings, alternating notebook order."""
from argparse import ArgumentParser
import json
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys

from compare_motion import GAMES, HERE, PINS, verify_sources
sys.path.insert(0, str(HERE.parent / "color-reads"))
from measure import sample


def compare(earlier, revised, kit, originals):
    verify_sources(earlier, revised)
    sources = {"earlier": earlier, "revised": revised}
    results = {}
    for name in GAMES:
        camera = originals / name
        expected = len(json.loads((camera / "pictures.json").read_bytes()))
        samples = {role: [] for role in sources}
        for pair in range(5):
            for role in (("earlier", "revised") if pair % 2 == 0 else ("revised", "earlier")):
                result = subprocess.check_output([sys.executable, __file__, sources[role], kit, camera, "--worker"])
                samples[role].append(json.loads(result))
        raw = [row for runs in samples.values() for row in runs]
        assert expected and len({r["camera_sha256"] for r in raw}) == 1
        assert all(r["controls"]["turns"] == r["controls"]["matching"] == expected for r in raw)
        cpu = {r: median(s["cpu_ms"] for s in runs) for r, runs in samples.items()}
        p95 = {r: median(s["p95_ms"] for s in runs) for r, runs in samples.items()}
        reduction = 1 - cpu["revised"] / cpu["earlier"]
        results[name] = {"samples": samples, "original_controls": expected, "median_cpu_ms": cpu,
                         "median_p95_ms": p95, "reduction": reduction,
                         "passed": reduction >= .15 and p95["revised"] <= p95["earlier"]*1.05}
        print(name, cpu, p95, file=sys.stderr, flush=True)
    return {"notebooks": PINS, "platform": platform.platform(), "python": platform.python_version(),
            "clock": "thread_time_ns inside Agent.step", "games": results,
            "passed": all(r["passed"] for r in results.values())}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("source", "kit", "camera"):
        cli.add_argument(key, type=Path)
    cli.add_argument("--candidate", type=Path)
    cli.add_argument("--worker", action="store_true")
    args = cli.parse_args()
    if args.worker:
        result = sample(args.source.resolve(), args.kit.resolve(), args.camera.resolve())
    else:
        if args.candidate is None:
            cli.error("Provide --candidate for a paired comparison")
        result = compare(args.source.resolve(), args.candidate.resolve(), args.kit.resolve(), args.camera.resolve())
    print(json.dumps(result, indent=2))
