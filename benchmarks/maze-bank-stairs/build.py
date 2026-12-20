"""Rebuild both exact notebooks from the corrected predecessor's source tree."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys

PARENT = '565a56a056717c2248f2076502ad709ef9d1e096b8e78cea03681c6ac06bf107'
TRIAL = 'b42863380381db81bebf305834f90134a6deb40f9471aa4644d244c0b5ed7438'
LAST_CHARGE = '12443bbae6d8a4c4d3ed67bd0c5cdfdacc915a01b7654b8011ebf1ddedb29d65'


def build(source, work):
    stage = work / 'source'
    shutil.copytree(source, stage, ignore=shutil.ignore_patterns('__pycache__'))
    books = []
    for name, identity in [('parent', PARENT), ('candidate', TRIAL)]:
        if name == 'candidate':
            subprocess.run(['patch', '-p1', '-i', str(Path(__file__).with_name('route.patch').resolve())],
                           cwd=stage, check=True)
        book = work / (name + '.ipynb')
        subprocess.run([sys.executable, stage / 'build_submission.py', book], check=True)
        data = book.read_bytes()
        assert sha256(data).hexdigest() == identity
        books.append(json.loads(data))
    a, b = books
    changed = [y['id'] for x, y in zip(a['cells'], b['cells'], strict=True) if x != y]
    assert changed == ['agent'] and {k:v for k,v in a.items() if k != 'cells'} == {k:v for k,v in b.items() if k != 'cells'}
    print(json.dumps(dict(parent=PARENT, candidate=TRIAL, changed_cells=changed)))


def build_last_charge(source, work):
    stage = work / 'source'
    shutil.copytree(source, stage, ignore=shutil.ignore_patterns('__pycache__'))
    base = work / 'parent.ipynb'
    subprocess.run([sys.executable, stage / 'build_submission.py', base], check=True)
    assert sha256(base.read_bytes()).hexdigest() == TRIAL
    subprocess.run(['patch', '-p1', '-i', str(Path(__file__).with_name('last-charge.patch').resolve())],
                   cwd=stage, check=True)
    book = work / 'candidate.ipynb'
    subprocess.run([sys.executable, stage / 'build_submission.py', book], check=True)
    assert sha256(book.read_bytes()).hexdigest() == LAST_CHARGE
    print(json.dumps(dict(parent=TRIAL, candidate=LAST_CHARGE)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('work', type=Path)
    parser.add_argument('--last-charge', action='store_true')
    args = parser.parse_args()
    (build_last_charge if args.last_charge else build)(args.source.resolve(), args.work.resolve())
