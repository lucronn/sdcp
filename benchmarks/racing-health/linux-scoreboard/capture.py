"""Record the released notebook on the two registered stock roads."""
from argparse import ArgumentParser
import json
import os
from pathlib import Path
import subprocess
import sys


HERE = Path(__file__).resolve().parent
BENCHMARKS = HERE.parents[1]
HOSTED = BENCHMARKS / "submission-output/public-roster/hosted-linux"
sys.path.insert(0, str(HOSTED))
from prepare import stage


def capture(root):
    protocol = json.loads((BENCHMARKS / "thrust-flight/control-table/protocol.json").read_bytes())
    release = {"release": "visible-gate-approach", "notebook": protocol["released"], "source": protocol["source"]}
    stage(root, notebook_release=release)
    kit = root / "kit"
    env = {**os.environ, "PYTHONPATH": str(kit)}
    records = BENCHMARKS / "unfamiliar-paddle/play.py"
    for name, date, salt in (("july", "2026-07-23", None), ("december", "2026-12-22", "score-read-dec22")):
        args = [sys.executable, records, root / "source", kit, root / "sdcp-contest.ipynb", root / name,
                "off_line", "--minutes", ".5", "--day", date, "--published"]
        if salt:
            args.extend(["--seed-salt", salt])
        with (root / (name + ".log")).open("x") as log:
            subprocess.run(args, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
        print("Captured", name, flush=True)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    capture(cli.parse_args().output.resolve())
