"""Build a portable source archive and verify the exact contest notebook from a clean install."""
import argparse
import gzip
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile

from study import HERE, PARENT
from pair import read, save


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def package(parent, kit, output):
    baseline = read(HERE.parents[1]/'maze-control-clock/frame-pacing/draw-stages/inputs.json')
    assert digest(parent) == baseline['source']
    pins = read(HERE/'builds.json')
    output.mkdir(parents=True)
    staged = output/'staged'
    with tarfile.open(parent) as original:
        original.extractall(staged, filter='data')
    for folder, test in ((PARENT, 'test_refill_strip.py'), (HERE, 'test_refill_value.py')):
        subprocess.run(['patch', '-p1', '-i', folder/'planner.patch'], cwd=staged, check=True)
        assert not (staged/'tests'/test).exists()
        shutil.copyfile(folder/test, staged/'tests'/test)
    assert digest(staged/'agent.py') == pins['trial']['agent']
    archive = output/'practice-source.tar.gz'
    with archive.open('wb') as raw, gzip.GzipFile(fileobj=raw, mode='wb', filename='', mtime=0) as compressed:
        with tarfile.open(fileobj=compressed, mode='w|', format=tarfile.GNU_FORMAT) as new:
            for source in sorted(p for p in staged.rglob('*') if p.is_file()):
                item = tarfile.TarInfo(source.relative_to(staged).as_posix())
                item.mode, item.size = 0o644, source.stat().st_size
                with source.open('rb') as data:
                    new.addfile(item, data)
    installed = output/'installed'
    with tarfile.open(archive) as original:
        original.extractall(installed, filter='data')
    notebook = output/'sdcp-contest.ipynb'
    subprocess.run([sys.executable,'build_submission.py',notebook], cwd=installed, check=True)
    assert digest(notebook) == pins['trial']['notebook']
    native, = [cell for cell in read(notebook)['cells'] if cell['id']=='native-helpers']
    subprocess.run([sys.executable,'-c',''.join(native['source'])+'\nassert all(results.values())'],
                   cwd=installed, check=True)
    env = dict(os.environ, PYTHONPATH=str(kit))
    result = subprocess.run([sys.executable, '-m','unittest','discover','-s','tests'], cwd=installed,
                            env=env, capture_output=True, text=True, check=True)
    (output/'installed-tests.txt').write_text(result.stdout + result.stderr)
    tested = re.search(r'^Ran (\d+) tests? in ', result.stderr, flags=re.M)
    assert tested and result.stderr.rstrip().endswith('OK')
    receipt = dict(parent=baseline['source'], source=digest(archive), notebook=digest(notebook),
                   agent=digest(installed/'agent.py'), installed_tests=int(tested[1]),
                   native_helpers=sorted(x.name for x in installed.glob('*.so')))
    save(output/'package.json', receipt)
    return receipt


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('parent','kit','output'):
        cli.add_argument(name, type=Path)
    a = cli.parse_args()
    print(json.dumps(package(a.parent.resolve(), a.kit.resolve(), a.output.resolve()), indent=2))
