"""Rebuild the two-arrow trial from the published maze-crossing source."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def rebuild(archive, root, notebook):
    ids = json.loads((HERE / 'identity.json').read_bytes())
    digest = lambda p: sha256(p.read_bytes()).hexdigest()
    assert digest(archive) == ids['parent_source']
    root.mkdir()
    with tarfile.open(archive) as bundle:
        bundle.extractall(root, filter='data')
    agent = root / 'agent.py'
    assert digest(agent) == ids['parent_agent']
    with TemporaryDirectory() as tmp:
        original = Path(tmp) / 'parent.ipynb'
        subprocess.run([sys.executable, 'build_submission.py', str(original)], cwd=root, check=True)
        assert digest(original) == ids['parent']
    subprocess.run(['patch', '-p1', '-i', str(HERE / 'player.patch')], cwd=root, check=True)
    assert digest(agent) == ids['candidate_agent']
    shutil.copyfile(HERE / 'test_recalled_corridor.py', root / 'tests/test_recalled_corridor.py')
    subprocess.run([sys.executable, 'build_submission.py', str(notebook)], cwd=root, check=True)
    assert digest(notebook) == ids['candidate']
    print(ids['candidate'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('archive', 'source', 'notebook'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    rebuild(args.archive.resolve(), args.source.resolve(), args.notebook.resolve())
