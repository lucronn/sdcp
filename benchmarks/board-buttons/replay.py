"""Replay the frozen button games through the original or downloaded notebook."""
from argparse import ArgumentParser
from contextlib import chdir
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory


FREEZE = "d9543daa0e7243b388244a2ac7d30836560211469234be2d1f541314320e1b42"
REFEREES = {
    "compare.py": "da5f974d59ef705d7c7512e44cf2d2e63d02cc355fc9b4c120be527006e03321",
    "replay.py": "7233254215fe8a1a3717a75294196b2d76ac50e3ceac64e46d51aa0db60d21be",
    "discs.py": "ca055ad0eddea2201252cf02c7c4edd9ee0d3d582e543fa0f6856f0bf78a93df",
    "outcomes.py": "da02a5c6e8f32812d1730c8e852b470c5dc1e0dc4056b7c141f6389bd20e00d0",
}


def frozen(lab, benchmarks):
    raw = (lab / "freeze.json").read_bytes()
    if sha256(raw).hexdigest() != FREEZE:
        raise ValueError("Wrong experiment")
    plan = json.loads(raw)
    base = benchmarks / "board-starts"
    sources = REFEREES | {"play.py": plan["source"]}
    for name, expected in sources.items():
        if sha256((base / name).read_bytes()).hexdigest() != expected:
            raise ValueError("Different board runner or referee: " + name)
    for name, field in (("play.py", "buttons"), ("start.html", "title")):
        if sha256(Path(__file__).with_name(name).read_bytes()).hexdigest() != plan[field]:
            raise ValueError("Different experiment source: " + name)
    sys.path.insert(0, str(base))
    return plan


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("lab", "benchmarks", "output"):
        cli.add_argument(arg, type=Path)
    cli.add_argument("--local", action="store_true", help="Replay the original trial before download")
    args = cli.parse_args()
    if not __debug__ or not sys.flags.isolated or not sys.dont_write_bytecode:
        cli.error("Use -I -B with assertions enabled")
    lab, benchmarks = args.lab.resolve(), args.benchmarks.resolve()
    plan = frozen(lab, benchmarks)
    import replay as boards

    # The public replay pins one experiment and its notebook cells at module scope.
    boards.FREEZE = FREEZE
    boards.CODE = plan["code"]
    with TemporaryDirectory() as stage, chdir(stage):
        report = boards.check(lab, benchmarks, args.local)
    boards.save(args.output, report)
    print(report["source"], report["matching_actions"], "identical actions")
