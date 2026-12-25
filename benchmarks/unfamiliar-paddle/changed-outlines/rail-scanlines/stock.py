"""Run the frozen participant through the normal four games and validate the notebook save layouts."""
from argparse import ArgumentParser
from hashlib import sha256
import json
import os
from pathlib import Path
from runpy import run_path
import subprocess
import sys

from build import BENCHMARKS, HERE, build


def stock(root, kit, candidate, *, saves=False, expected_notebook=None):
    inputs = json.loads((BENCHMARKS/'submission-output/public-roster/hosted-linux/inputs.json').read_bytes())
    for name, expected in inputs['files'].items():
        if sha256((kit/name).read_bytes()).hexdigest() != expected:
            raise ValueError(f'Public organizer file differs from the pinned kit: {name}')
    root.mkdir(parents=True)
    records = root / 'records'
    book = candidate / 'sdcp-contest.ipynb'
    identity = expected_notebook or json.loads((HERE / 'builds.json').read_bytes())['trial']['notebook']
    assert sha256(book.read_bytes()).hexdigest() == identity
    with (root/'stock.log').open('wb') as log:
        subprocess.run([sys.executable, 'practice_notebook.py', book, root/'circuit', '--official', kit,
                        '--games', 'all', '--minutes', '.5', '--practice-date', '2026-07-23',
                        '--reuse-tool-catalog', '--hash-frames'], cwd=candidate/'installed',
                       stdout=log, stderr=subprocess.STDOUT, check=True)
    roster = run_path(str(BENCHMARKS/'crate-pushing/goal-check/roster.py'))
    roster['retain_circuit'](root/'circuit', records/'current', identity)
    if saves:
        subprocess.run(['sudo', 'install', '-d', '-o', str(os.getuid()), '-g', str(os.getgid()), '/kaggle'],
                       check=True)
        subprocess.run(['sudo', 'install', '-m', '0444', book, '/entry.ipynb'], check=True)
        helpers = json.loads((candidate/'package.json').read_bytes())['native_helpers']
        subprocess.run([sys.executable, BENCHMARKS/'four-color-memory/sequences/save_layouts.py',
                        kit.parent, records/'saves', '--notebook-sha256', identity,
                        '--expected-helpers', *helpers], check=True)


def hosted(root):
    root.mkdir()
    pins = json.loads((HERE/'builds.json').read_bytes())
    selected = root/'previous'
    prepare = run_path(str(BENCHMARKS/'submission-output/public-roster/hosted-linux/prepare.py'))
    prepare['stage'](selected, notebook_release=pins['previous'], keep_source_archive=True)
    kit = selected/'kit'
    candidate = root/'trial'
    build(selected/'practice-source.tar.gz', kit, candidate)
    stock(root/'stock', kit, candidate, saves=True)
    output = root/'evidence'
    output.mkdir()
    run_path(str(BENCHMARKS/'mixed-practice-roster/evidence.py'))['archive'](
        root/'stock/records', output/'ubuntu-stock.tar.gz')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--kit', type=Path)
    parser.add_argument('--candidate', type=Path)
    parser.add_argument('--saves', action='store_true', help='Run both organizer save layouts in an isolated Linux runner')
    parser.add_argument('--expected-notebook', help='SHA-256 of a separately frozen local candidate')
    args = parser.parse_args()
    if args.kit is None and args.candidate is None:
        hosted(args.root.resolve())
    elif args.kit is not None and args.candidate is not None:
        stock(args.root.resolve(), args.kit.resolve(), args.candidate.resolve(), expected_notebook=args.expected_notebook, saves=args.saves)
    else:
        parser.error('Local play needs both --kit and --candidate')
