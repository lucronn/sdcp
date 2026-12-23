"""Compare whole decisions on three original Frogger cameras. Process startup is outside the timer."""
from argparse import ArgumentParser
from hashlib import file_digest
import json
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
GAMES = ("may", "july", "august")
sys.path.insert(0, str(HERE.parent / "color-reads"))
from measure import replay, sample


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def count(source, kit, camera):
    sys.path[:0] = [str(source),str(kit)]
    import moving_lanes
    read = moving_lanes.half_image
    calls = 0
    def counted(jpeg):
        nonlocal calls
        calls += 1
        return read(jpeg)
    moving_lanes.half_image = counted
    controls = replay(source, kit, camera)
    return {"half_image_calls": calls, "controls": controls}


def compare(stock, trial, kit, originals):
    sources = {"release":stock, "trial":trial}
    pins = json.loads((HERE / "builds.json").read_bytes())
    with TemporaryDirectory() as temporary:
        book = Path(temporary) / "contest.ipynb"
        for role, source in sources.items():
            subprocess.run([sys.executable, "build_submission.py", book], cwd=source, check=True)
            assert digest(book) == pins[role]["notebook"] and digest(source/"moving_lanes.py") == pins[role]["reader"]
    report = {"platform":platform.platform(), "notebooks":pins, "games":{}}
    for game in GAMES:
        camera = originals / ("onward-trial-" + game)
        def worker(role, mode):
            return json.loads(subprocess.check_output([sys.executable, __file__, sources[role],
                kit, camera, "--worker", mode]))
        counts = {role:worker(role, "count") for role in sources}
        runs = {role:[] for role in sources}
        for i in range(4):
            for role in (("release","trial") if i%2 == 0 else ("trial","release")):
                runs[role].append(worker(role, "time"))
        total = {k:median(r["cpu_ms"] for r in v) for k,v in runs.items()}
        p95 = {k:median(r["p95_ms"] for r in v) for k,v in runs.items()}
        records = [r for seq in runs.values() for r in seq]
        controls = [r["controls"] for r in [*records, *counts.values()]]
        assert len({r["camera_sha256"] for r in records}) == 1
        same = all(r["matching"] == r["turns"] == controls[0]["turns"] for r in controls)
        gain = 1-total["trial"]/total["release"]
        entry = {"counts":counts, "samples":runs, "median_cpu_ms":total, "median_p95_ms":p95,
                 "reduction":gain, "same_controls":same,
                 "passed":same and gain >= .05 and p95["trial"] <= p95["release"]*1.05}
        report["games"][game] = entry
        print(game, counts["trial"]["controls"]["matching"], total, p95, round(gain,4), file=sys.stderr, flush=True)
    report["passed"] = all(r["passed"] for r in report["games"].values())
    return report


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source","kit","cameras"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--candidate", type=Path)
    cli.add_argument("--worker", choices=("count","time"))
    args = cli.parse_args()
    source, kit, cameras = (p.resolve() for p in (args.source,args.kit,args.cameras))
    if args.worker:
        result = (count if args.worker == "count" else sample)(source, kit, cameras)
    else:
        result = compare(source, args.candidate.resolve(), kit, cameras)
    print(json.dumps(result, indent=2))
