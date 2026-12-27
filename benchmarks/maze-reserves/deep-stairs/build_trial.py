"""Rebuild from the selected notebook's public source, then exercise the installed package."""
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
PARENT = BENCH / "ring-stacking/brief"
CAMERA = HERE.parent / "visible-charge/last-point/reduced-camera"


def read(path):
    return json.loads(path.read_bytes())


def build_trial(archive, kit, output):
    build = run_path(str(BENCH / "flapping-gaps/court-and-opening/flap-window/build.py"))["build"]
    with TemporaryDirectory() as temp:
        work = Path(temp)
        with tarfile.open(archive) as source:
            for name in ("agent.py", "mask_windows.py", "mask_windows.c"):
                source.extract(name, work, filter="data")
        for name in ("stairs.patch", "ink.patch"):
            subprocess.run(["git", "apply", HERE / name], cwd=work, check=True)
        updates = {f: f.name for f in work.iterdir()}
        for name in ("test_deep_stairs.py", "test_counter_ink.py"):
            updates[HERE / name] = "tests/" + name
        return build(archive, kit, output, base=PARENT, updates=updates)


if __name__ == "__main__":
    print(json.dumps(build_trial(*(Path(p).resolve() for p in sys.argv[1:])), indent=2))
