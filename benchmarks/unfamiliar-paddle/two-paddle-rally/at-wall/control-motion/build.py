"""Build the motion-checking trial from the selected, immutable source release."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3]/"racing-health/racing-side-clearance"))
from release_package import pack_staged


def build(source, kit, root, study=HERE):
    pins = json.loads((study/"pins.json").read_bytes())
    assert sha256(source.read_bytes()).hexdigest() == pins["source"]
    root.mkdir()
    staged = root/"staged"
    with tarfile.open(source) as archive:
        archive.extractall(staged, filter="data")
    subprocess.run(["patch","-p1","-i",HERE/"motion.patch"],cwd=staged,check=True)
    if study != HERE:
        subprocess.run(["patch","-p1","-i",study/"steady.patch"],cwd=staged,check=True)
    shutil.copyfile(study/"test_paddle_motion.py",staged/"tests/test_paddle_motion.py")
    return pack_staged(staged,kit,root,{"source":pins["source"]},{"notebook":pins["trial"]})


if __name__ == "__main__":
    print(build(*(Path(v).resolve() for v in sys.argv[1:])))
