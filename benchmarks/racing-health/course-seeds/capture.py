"""Exercise the regular notebook practice CLI on four registered courses."""
from argparse import ArgumentParser
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tarfile
from zipfile import ZIP_DEFLATED, ZipFile

from build import BASE, HERE, NOTEBOOK, build

HOSTED = HERE.parents[1] / 'submission-output/public-roster/hosted-linux'
sys.path.insert(0, str(HOSTED))
from prepare import fetch, stage_kit, verified

DOWNLOAD = 'https://github.com/lucronn/sdcp/releases/download/'
PACKAGE = '14a4de5a8d884b915c0cffa5a053c3c676dbdab93b4d709a74bdd090276a5e94'
UPDATED = '4f2ec34f1235a90a209c36093c6d716a64d8a014cc612b576e3c997eef2f1d03'
RUNS = [('stock', None), ('layout-a', 314159), ('layout-b', 271828), ('repeat-a', 314159)]


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def prepare(root, *, sparse=False):
    root.mkdir(parents=True)
    kit = root / 'kit'
    pins = json.loads((HOSTED / 'inputs.json').read_bytes())
    stage_kit(kit, pins)
    book = root / 'contest.ipynb'
    book.write_bytes(verified(fetch(DOWNLOAD+'visible-gate-approach/sdcp-contest.ipynb'), NOTEBOOK, 'released driver'))
    parent = root / 'parent.tar.gz'
    parent.write_bytes(verified(fetch(DOWNLOAD+'linux-racing-scoreboard/practice-source.tar.gz'), BASE, 'practice parent'))
    package = root / 'practice-source.tar.gz'
    build(parent, package, sparse=sparse)
    assert digest(package) == (UPDATED if sparse else PACKAGE)
    src = root / 'source'
    with tarfile.open(package) as tar:
        tar.extractall(src, filter='data')
    subprocess.run([sys.executable, 'build_submission.py', root/'rebuilt.ipynb'], cwd=src, check=True)
    assert (root/'rebuilt.ipynb').read_bytes() == book.read_bytes()
    native, = [c for c in json.loads(book.read_bytes())['cells'] if c['id'] == 'native-helpers']
    subprocess.run([sys.executable, '-c', ''.join(native['source'])+'\nassert all(results.values())'], cwd=src, check=True)
    with (root/'package-tests.log').open('w') as log:
        subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests'], cwd=src,
                       env={**os.environ,'PYTHONPATH':str(kit)}, stdout=log, stderr=subprocess.STDOUT, check=True)
    log = (root/'package-tests.log').read_text()
    expected = 550 if sparse else 549
    assert 'skipped' not in log and f'Ran {expected} tests' in log and log.rstrip().endswith('OK')
    return pins


def capture(root):
    pins = prepare(root)
    kit = root/'kit'
    bundle = root/'runtime-files.zip'
    with ZipFile(bundle, 'x', compression=ZIP_DEFLATED) as out:
        for name, expected in sorted(pins['files'].items()):
            verified((kit/name).read_bytes(), expected, name)
            out.write(kit/name, name)
    archive_sha = digest(bundle)
    for name, seed in RUNS:
        cmd = [sys.executable, root/'source/practice_notebook.py', root/'contest.ipynb', root/name,
               '--official', bundle if name=='repeat-a' else kit, '--game','off_line','--minutes','.5',
               '--practice-date','2026-07-23','--hash-frames']
        if seed is not None:
            cmd.extend(['--racing-course-seed', str(seed)])
        with (root/(name+'.log')).open('x') as log:
            subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, check=True)
        print('Finished', name, flush=True)
    assert all(digest(kit/name)==expected for name,expected in pins['files'].items())
    assert digest(bundle)==archive_sha
    report = dict(system=platform.system(), arch=platform.machine(), dataset=pins['commit'], verified_files=len(pins['files']),
                  source_zip=pins['official_zip_sha256'], repacked_input_zip=archive_sha, notebook=NOTEBOOK,
                  package=PACKAGE, github_run=os.environ.get('GITHUB_RUN_ID'), sequence=RUNS)
    (root/'capture.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    capture(parser.parse_args().root.resolve())
