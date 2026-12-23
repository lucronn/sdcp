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


def run(root):
    parent = root / 'parent'
    portable = root / 'portable'
    stage(parent, notebook_release=json.loads((HERE / 'release.json').read_bytes()),
          keep_source_archive=True)
    subprocess.run([sys.executable, BENCH / 'racing-health/racing-side-clearance/release_package.py',
                    parent / 'practice-source.tar.gz', parent / 'kit', portable,
                    '--study', HERE, '--tests', 'test_disc_board.py'], check=True)
    receipt = json.loads((portable / 'package.json').read_bytes())
    assert receipt == json.loads((HERE / 'package.json').read_bytes())
    subprocess.run(['sudo', 'mkdir', '-p', '/kaggle'], check=True)
    subprocess.run(['sudo', 'chown', str(os.getuid()), '/kaggle'], check=True)
    subprocess.run(['sudo', 'install', '-m', '0444', portable / 'sdcp-contest.ipynb', '/entry.ipynb'],
                   check=True)
    subprocess.run([sys.executable, BENCH / 'four-color-memory/sequences/save_layouts.py',
                    parent, root / 'saves', '--notebook-sha256', receipt['notebook']], check=True)


if __name__ == '__main__':
    run(Path(sys.argv[1]).resolve())
