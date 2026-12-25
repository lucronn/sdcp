"""Package the desktop reader, compare frozen file identities and run installed tests."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
BENCH = next(p for p in HERE.parents if p.name == "benchmarks")
sys.path.insert(0, str(BENCH / "racing-health/racing-side-clearance"))
from release_package import pack_staged


def build(source, kit, output):
    parent = json.loads((HERE.parent / "package.json").read_bytes())
    trial = json.loads((HERE / "candidate.json").read_bytes())
    if sha256(source.read_bytes()).hexdigest() != parent["source"]:
        raise ValueError("Wrong source archive for the frozen spelling reader")
    output.mkdir()
    staged = output / "source"
    with tarfile.open(source) as archive:
        archive.extractall(staged, filter="data")
    subprocess.run(["patch", "-p1", "-i", HERE / "notebook.patch"], cwd=staged, check=True)
    for name in ("ocr_client.py", "ocr_worker.py", "menu_readback.py"):
        shutil.copyfile(HERE / name, staged / name)
    shutil.copyfile(HERE / "test_menu_readback.py", staged / "tests/test_menu_readback.py")
    for name, digest in trial["files"].items():
        if sha256((staged / name).read_bytes()).hexdigest() != digest:
            raise ValueError("Frozen source mismatch in " + name)
    return pack_staged(staged, kit, output, parent, trial)


if __name__ == "__main__":
    print(build(*(Path(arg).resolve() for arg in sys.argv[1:])))
