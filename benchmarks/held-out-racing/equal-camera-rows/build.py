"""Apply the camera change to the released source and rebuild its normal notebook."""
from hashlib import sha256
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory
import json
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
BASE = BENCH / "odd-color-tiles/faint-colors"


def build(parent, kit, output):
    pins = json.loads((BASE / "package.json").read_bytes())
    if sha256(parent.read_bytes()).hexdigest() != pins["source"]:
        raise ValueError("Unexpected parent source archive")
    with TemporaryDirectory() as directory:
        source = Path(directory) / "jpeg_rows.c"
        with tarfile.open(parent) as archive:
            source.write_bytes(archive.extractfile("jpeg_rows.c").read())
        subprocess.run(["patch", "-p1", "-i", str(HERE/"reader.patch")], cwd=directory, check=True)
        builder = run_path(str(BENCH/"flapping-gaps/court-and-opening/flap-window/build.py"))
        return builder["build"](parent, kit, output, base=BASE, updates={
            source: "jpeg_rows.c",
            HERE / "test_repeated_camera_rows.py": "tests/test_repeated_camera_rows.py",
        })


if __name__ == "__main__":
    print(json.dumps(build(*(Path(item).resolve() for item in sys.argv[1:])), indent=2))
