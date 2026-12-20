"""Build the two study launchers from the archived rehearsal and worker."""
import argparse
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
WORKER = HERE.parent
sys.path.insert(0, str(WORKER))
from build_worker import build


def prepare(output):
    output.mkdir(parents=True, exist_ok=True)
    canonical = WORKER.parents[1] / "rehearse-cave-worker.py"
    for name, original in (("rehearse.py", canonical.read_text()), ("worker.sh", build())):
        target = output / name
        with target.open("x") as stream:
            stream.write(original)
        subprocess.run(["patch", "-s", str(target), str(HERE / (name + ".patch"))], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    prepare(parser.parse_args().output)
