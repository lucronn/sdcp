"""Rebuild the published flower planner with the selected notebook's early reader."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
BENCH = next(p for p in HERE.parents if p.name == "benchmarks")
sys.path.insert(0, str(BENCH / "racing-health/racing-side-clearance"))
from release_package import pack_staged

sys.path.insert(0, str(BENCH / "decision-timing/ordinary-practice/maze-opening"))
from candidate import OLD, NEW


def freeze(archive, kit, output):
    prior = json.loads((HERE.parent / "download.json").read_bytes())
    assert sha256(archive.read_bytes()).hexdigest() == prior["source"]
    folder = output / "staged"
    folder.mkdir(parents=True)
    with tarfile.open(archive) as src:
        src.extractall(folder, filter="data")
    agent = folder / "agent.py"
    pinned = json.loads((HERE.parent / "builds.json").read_bytes())["trial"]["agent"]
    assert sha256(agent.read_bytes()).hexdigest() == pinned
    text = agent.read_text()
    assert text.count(OLD) == 1 and NEW not in text
    agent.write_text(text.replace(OLD, NEW))
    preliminary = output / "preliminary.ipynb"
    subprocess.run(
        [sys.executable, "-B", "build_submission.py", preliminary],
        cwd=folder,
        check=True,
    )
    trial = dict(
        agent=sha256(agent.read_bytes()).hexdigest(),
        notebook=sha256(preliminary.read_bytes()).hexdigest(),
    )
    return pack_staged(folder, kit, output, prior, trial)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for arg in ("previous_source", "kit", "output"):
        parser.add_argument(arg, type=Path)
    a = parser.parse_args()
    result = freeze(a.previous_source.resolve(), a.kit.resolve(), a.output.resolve())
    print(json.dumps(result, indent=2))
