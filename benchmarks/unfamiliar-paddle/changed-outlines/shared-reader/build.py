"""Rebuild the contest notebook with only the shared native outline patch changed."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[2]
sys.path.insert(0, str(BENCH / "racing-health/racing-side-clearance"))
from release_package import pack_staged


def build(archive, kit, output):
    pin = json.loads((BENCH / "four-color-memory/visible-click-response/contest-selection/release.json").read_bytes())
    if hashlib.sha256(archive.read_bytes()).hexdigest() != pin["source"]:
        raise ValueError("Wrong parent source")
    output.mkdir()
    source = output / "source"
    with tarfile.open(archive) as tar:
        tar.extractall(source, filter="data")
    subprocess.run(["patch", "-p1", "-i", HERE / "outline.patch"], cwd=source, check=True)
    candidate = json.loads((HERE / "candidate.json").read_bytes())
    result = pack_staged(source, kit, output, pin, candidate)
    if any(candidate[key] != result[key] for key in ("notebook", "source", "agent")):
        raise ValueError("Rebuilt package differs from the registered candidate")
    return result


if __name__ == "__main__":
    print(build(*(Path(s).resolve() for s in sys.argv[1:])))
