"""Rebuild the trial from the public five-rail-rows source archive."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]/'racing-health/racing-side-clearance'))
from release_package import pack_staged


def build(source, kit, output):
    pins = json.loads((HERE/'pins.json').read_bytes())
    assert sha256(source.read_bytes()).hexdigest() == pins['parent_source']
    output.mkdir()
    staged = output/'staged'
    with tarfile.open(source) as archive:
        archive.extractall(staged, filter='data')
    subprocess.run(['patch','-p1','-i',HERE/'rally.patch'], cwd=staged, check=True)
    shutil.copyfile(HERE/'test_two_paddle_rally.py', staged/'tests/test_two_paddle_rally.py')
    return pack_staged(staged, kit, output, {'source':pins['parent_source']}, {'notebook':pins['trial']})


if __name__ == '__main__':
    print(build(*(Path(v).resolve() for v in sys.argv[1:])))
