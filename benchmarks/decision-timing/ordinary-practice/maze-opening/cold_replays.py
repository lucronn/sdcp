"""Time the actual constructor and two January moves in alternating fresh participant processes."""
from argparse import ArgumentParser
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.request import urlopen
import shutil

from record import HERE, MAZE, read
from opening_player import extract


def run(stage, output, archive=None):
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        if archive is None:
            receipt = read(MAZE / "flower-then-stairs/january-archive.json")
            archive = work / receipt["asset"]
            with urlopen(receipt["url"], timeout=120) as src, archive.open("wb") as dst:
                shutil.copyfileobj(src, dst)
        trace = work / "opening"
        extract(archive, trace)
        def sample(role, *, profile=False):
            source = output / "games" / ("august-" + role) / "notebook"
            cmd = [sys.executable, HERE / "opening_player.py", "replay", source, stage / "kit", trace]
            if role == "trial":
                cmd.append("--early-readers")
            if profile:
                cmd.append("--profile")
            return json.loads(subprocess.check_output(cmd))

        pairs = []
        for i in range(10):
            order = ("released", "trial") if i % 2 == 0 else ("trial", "released")
            pairs.append({role: sample(role) for role in order})
        profile = {role: sample(role, profile=True) for role in ("released", "trial")}
    summary = {}
    for role in ("released", "trial"):
        rows = [p[role] for p in pairs]
        summary[role] = {name: median(get_time(r)/1e6 for r in rows) for name,get_time in (
            ("constructor_ms", lambda r:r["constructor"]["wall_ns"]),
            ("first_decision_ms", lambda r:r["calls"][0]["wall_ns"]),
            ("second_decision_ms", lambda r:r["calls"][1]["wall_ns"]),
            ("constructor_and_first_two_ms",lambda r:r["constructor"]["wall_ns"] + sum(c["wall_ns"] for c in r["calls"])))}
    return {"fresh_pairs":pairs,"profile":profile,"median":summary}


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("stage", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--archive", type=Path)
    args = parser.parse_args()
    all_runs = run(args.stage.resolve(), args.output.resolve(), args.archive)
    (args.output / "historical-openings.json").write_text(json.dumps(all_runs, indent=2, allow_nan=False) + "\n")
    print(json.dumps(all_runs["median"], indent=2))
