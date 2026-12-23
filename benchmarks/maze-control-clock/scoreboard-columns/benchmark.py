"""Alternate complete player processes and compare their four registered timing pairs."""
from argparse import ArgumentParser
from datetime import datetime, timezone
import json
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def sample(root, camera, mode, role):
    output = subprocess.check_output([sys.executable, HERE / "measure.py", root / role, camera, mode, role])
    return json.loads(output)


def fidelity(root, games):
    report = {}
    for name, camera in games.items():
        report[name] = {}
        for mode in (("controls",) if name == "january" else ("boxes", "controls")):
            before, after = [sample(root, camera, mode, role) for role in ("release", "trial")]
            if before != after:
                raise ValueError(f"{name} {mode} differ between notebooks")
            report[name][mode] = before
    return report


def benchmark(root, camera):
    modes = ("reader", "moves")
    roles = ("release", "trial")
    for mode in modes:
        for role in roles:
            sample(root, camera, mode, role)
    batches = []
    for index in range(4):
        order = roles if index % 2 == 0 else roles[::-1]
        measured = {}
        for mode in modes:
            measured[mode] = {role: sample(root, camera, mode, role) for role in order}
            values = {(v["decisions"],v["values_sha256"]) for v in measured[mode].values()}
            if len(values) != 1 or next(iter(values))[0] != 599:
                raise ValueError("Some returned controls or readings differ")
        batches.append(measured)
    summaries = {}
    for mode, metric in (("reader","cpu_ns"), ("moves","cpu_ns"), ("moves","p95_cpu_ns")):
        before, after = [median([b[mode][role][metric] for b in batches]) for role in roles]
        summaries[mode+"_"+metric] = dict(release=before, trial=after, saving=1-after/before)
    passed = (summaries["reader_cpu_ns"]["saving"] >= .30 and summaries["moves_cpu_ns"]["saving"] >= .04
              and summaries["moves_p95_cpu_ns"]["saving"] >= -.05)
    return dict(host=platform.platform(), machine=platform.machine(), python=platform.python_version(),
                measured_utc=datetime.now(timezone.utc).isoformat(), summary=summaries, timing_passed=passed,
                batches=batches)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("camera", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    result = benchmark(args.root.resolve(), args.camera.resolve())
    args.output.write_text(json.dumps(result)+"\n")
    print(json.dumps({k:v for k,v in result.items() if k!="batches"},indent=2))
