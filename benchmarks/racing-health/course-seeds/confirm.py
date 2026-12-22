"""Repeat both sparse courses using the updated reader in the normal practice command."""
from argparse import ArgumentParser
import json
from pathlib import Path
import subprocess
import sys

from capture import NOTEBOOK, UPDATED, digest, prepare


def confirm(root):
    pins=prepare(root,sparse=True)
    kit=root/'kit'
    for name,seed in [('layout-a',314159),('layout-b',271828)]:
        args=[sys.executable,root/'source/practice_notebook.py',root/'contest.ipynb',root/name,
              '--official',kit,'--game','off_line','--minutes','.5','--practice-date','2026-07-23',
              '--hash-frames','--racing-course-seed',str(seed)]
        with (root/(name+'.log')).open('x') as log:
            subprocess.run(args,stdout=log,stderr=subprocess.STDOUT,check=True)
        print('Finished',name,flush=True)
    assert all(digest(kit/name)==expected for name,expected in pins['files'].items())
    (root/'identity.json').write_text(json.dumps(dict(package=UPDATED,notebook=NOTEBOOK,kit=pins['commit']),indent=2)+'\n')


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    confirm(p.parse_args().root.resolve())
