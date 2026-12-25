"""Apply the reader to the most recent published practice source and reinstall it."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
CLOCK = BENCH / "maze-control-clock/printed-reader-circuits"
OPTICS = BENCH / "four-color-memory/flash-format/independent-modes/printed-buttons/stable-spelling/desktop-reader"
PARENT = OPTICS / "prepared/short-lines/paired-views/label-regions"


def read(path):
    return json.loads(path.read_bytes())


def build(archive, kit, output):
    sys.path.insert(0, str(BENCH / "racing-health/racing-side-clearance"))
    from release_package import pack_staged
    prev = read(CLOCK / "package.json")
    if sha256(archive.read_bytes()).hexdigest() != prev["source"]:
        raise ValueError("Expected the mac-stock-clock-comparison practice source")
    output.mkdir()
    staged = output / "source"
    with tarfile.open(archive) as src:
        src.extractall(staged,filter="data")
    subprocess.run(["patch","-p1","-i",HERE / "reader.patch"],cwd=staged,check=True)
    shutil.copyfile(HERE/"test_rival_word.py",staged/"tests/test_rival_word.py")
    return pack_staged(staged,kit,output,prev,read(HERE/"candidate.json"))


if __name__=="__main__":
    build(*(Path(v).resolve() for v in sys.argv[1:]))
