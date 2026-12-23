"""Time the same ten-minute score check, from full JPEGs or exact score strips."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
import time

from camera import read_camera
from strips import read_strips


def check(reader, source, pictures):
    started = time.perf_counter()
    cpu = time.process_time()
    score = reader(source, pictures, {"full": 600})
    wall = time.perf_counter() - started
    cpu = time.process_time() - cpu
    raw = json.dumps(score, sort_keys=True, separators=(",", ":")).encode()
    return {"wall_s": round(wall, 4), "cpu_s": round(cpu, 4),
            "result_sha256": sha256(raw).hexdigest(), "decisions": score["decisions"]}


def timed(source, full, strips):
    def sample(profile):
        args = [sys.executable, __file__, source, full, strips, "--one", profile]
        return json.loads(subprocess.check_output(args))

    full_first = ("full", "strips")
    warm = {name: sample(name) for name in full_first}
    times = []
    for order in (full_first, full_first[::-1], full_first, full_first[::-1]):
        times.append({"order": list(order), "samples": {name: sample(name) for name in order}})
    values = [*warm.values(), *(s for pair in times for s in pair["samples"].values())]
    if len({(s["result_sha256"], s["decisions"]) for s in values}) != 1 or values[0]["decisions"] != 2999:
        raise ValueError("The two score checks returned different evidence")
    medians = {name: median(p["samples"][name]["wall_s"] for p in times) for name in full_first}
    faster = all(p["samples"]["strips"]["wall_s"] < p["samples"]["full"]["wall_s"] for p in times)
    return {"system": platform.system(), "machine": platform.machine(), "python": platform.python_version(),
            "warmup": warm, "pairs": times, "median_wall_s": medians,
            "ratio": round(medians["full"] / medians["strips"], 2),
            "passed_twofold": faster and medians["full"] >= 2 * medians["strips"]}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("full", type=Path)
    cli.add_argument("strips", type=Path)
    cli.add_argument("--one", choices=("full", "strips"))
    args = cli.parse_args()
    if args.one:
        reader, path = (read_camera, args.full) if args.one == "full" else (read_strips, args.strips)
        result = check(reader, args.source.resolve(), path)
    else:
        result = timed(args.source.resolve(), args.full.resolve(), args.strips.resolve())
    print(json.dumps(result, indent=2))
