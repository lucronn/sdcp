"""Rebuild the frozen translation change in the previously selected notebook."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[3]
sys.path.insert(0,str(BENCH / "racing-health/racing-side-clearance"))
from release_package import pack_staged


def build(archive, kit, output):
    parent = json.loads((HERE.parent / "release.json").read_bytes())
    candidate = json.loads((HERE / "candidate.json").read_bytes())
    if sha256(archive.read_bytes()).hexdigest() != parent["source"]:
        raise ValueError("Incorrect starting source archive")
    output.mkdir()
    staged = output / "staged"
    with tarfile.open(archive) as packed:
        packed.extractall(staged,filter="data")
    subprocess.run(["patch","-p1","-i",HERE / "translation.patch"],cwd=staged,check=True)
    shutil.copyfile(HERE / "test_translation_fade.py", staged / "tests/test_translation_fade.py")
    assert sha256((staged / "flash_sequence.py").read_bytes()).hexdigest() == candidate["reader"]
    return pack_staged(staged, kit, output, parent, candidate)


if __name__ == "__main__":
    print(build(*(Path(arg).resolve() for arg in sys.argv[1:])))
