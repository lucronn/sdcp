"""Rebuild the frozen candidate and run its notebook under both Kaggle mount layouts."""
from pathlib import Path
import json
import os
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
sys.path.insert(0, str(BENCH / 'submission-output/public-roster/hosted-linux'))
from prepare import stage


def run(root, window=False, study_name=None):
    study = HERE / (study_name or ('window' if window else ''))
    test_pattern, = sorted(study.glob('test_*.py'))
    parent = root / 'parent'
    portable = root / 'portable'
    stage(parent, notebook_release=json.loads((study / 'release.json').read_bytes()),
          keep_source_archive=True)
    subprocess.run([sys.executable, BENCH / 'racing-health/racing-side-clearance/release_package.py',
                    parent / 'practice-source.tar.gz', parent / 'kit', portable,
                    '--study', study, '--tests', test_pattern.name], check=True)
    receipt = json.loads((portable / 'package.json').read_bytes())
    assert receipt == json.loads((study / 'package.json').read_bytes())
    subprocess.run(['sudo', 'mkdir', '-p', '/kaggle'], check=True)
    subprocess.run(['sudo', 'chown', str(os.getuid()), '/kaggle'], check=True)
    subprocess.run(['sudo', 'install', '-m', '0444', portable / 'sdcp-contest.ipynb', '/entry.ipynb'],
                   check=True)
    subprocess.run([sys.executable, BENCH / 'four-color-memory/sequences/save_layouts.py',
                    parent, root / 'saves', '--notebook-sha256', receipt['notebook'],
                    '--expected-helpers', *receipt['native_helpers']], check=True)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--window', action='store_true')
    parser.add_argument('--study', choices=('visible-brackets', 'visible-brackets/fast', 'visible-brackets/dispatch',
                                           'fixed-depth/lookahead'))
    args = parser.parse_args()
    run(args.root.resolve(), args.window, args.study)
