"""Build and test the camera-calibrated flapping participant from its pinned parent."""
from argparse import ArgumentParser
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[2]


def build(parent, kit, output, *, base=HERE.parent, updates=None):
    pins = json.loads((base / "package.json").read_bytes())
    if sha256(parent.read_bytes()).hexdigest() != pins["source"]:
        raise ValueError("Expected the pinned parent source archive")
    staged = output / "staged"
    staged.mkdir(parents=True)
    with tarfile.open(parent) as archive:
        archive.extractall(staged, filter="data")
    if updates is None:
        updates = {HERE / "flap_flight.py": "flap_flight.py",
                   HERE / "test_flap_window.py": "tests/test_flap_window.py"}
    for source, destination in updates.items():
        shutil.copyfile(source, staged / destination)
    book = output / "from-source.ipynb"
    subprocess.run([sys.executable, "build_submission.py", book], cwd=staged, check=True,
                   env={**os.environ, "PYTHONDONTWRITEBYTECODE":"1"})
    target = {"agent":sha256((staged/"agent.py").read_bytes()).hexdigest(),
              "notebook":sha256(book.read_bytes()).hexdigest(),
              "additional_native_helpers":["fifteen_walk_v1.so"]}
    sys.path.insert(0,str(BENCH/"racing-health/racing-side-clearance"))
    from release_package import pack_staged
    return pack_staged(staged, kit, output, pins, target)


if __name__ == "__main__":
    parser=ArgumentParser(description=__doc__)
    for key in ("parent","kit","output"):
        parser.add_argument(key,type=lambda s:Path(s).resolve())
    print(json.dumps(build(**vars(parser.parse_args())),indent=2))
