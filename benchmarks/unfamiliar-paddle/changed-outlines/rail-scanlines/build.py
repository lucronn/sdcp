"""Rebuild the frozen scanline reader from the published changed-outline sources."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
BENCHMARKS = HERE.parents[2]
sys.path.insert(0, str(BENCHMARKS / 'racing-health/racing-side-clearance'))
from release_package import pack_staged


def build(source, kit, output):
    pins = json.loads((HERE / 'builds.json').read_bytes())
    assert sha256(source.read_bytes()).hexdigest() == pins['previous']['source']
    output.mkdir(parents=True)
    staged = output / 'staged'
    with tarfile.open(source) as package:
        package.extractall(staged, filter='data')
    subprocess.run(['patch', '-p1', '-i', HERE / 'reader.patch'], cwd=staged, check=True)
    shutil.copyfile(HERE / 'test_scanline_edges.py', staged / 'tests/test_scanline_edges.py')
    return pack_staged(staged, kit, output, pins['previous'], pins['trial'])


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    for name in ('source', 'kit', 'output'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    print(build(args.source.resolve(), args.kit.resolve(), args.output.resolve()))
