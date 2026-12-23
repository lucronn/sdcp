"""Reconstruct all six native pairs from their published original archives."""
from argparse import ArgumentParser
from pathlib import Path
import shutil
import subprocess
import sys
from urllib.request import urlopen

from measure import HERE,PUZZLE,read

sys.path.insert(0,str(PUZZLE.parent/'racing-health/visible-lookahead'))
from race_archives import unpack_archive


def verify(root):
    root.mkdir()
    inputs=read(HERE/'archives.json')
    archive=root/'camera.tar.zst'
    for name,record in inputs['assets'].items():
        with urlopen(record['url'],timeout=120) as src,archive.open('wb') as dest:
            shutil.copyfileobj(src,dest)
        unpack_archive(record,archive,root/name)
        host=read(root/name/'evidence/host.json')
        assert host['job']==inputs['run']
    archive.unlink()
    subprocess.run([sys.executable,HERE/'measure.py',root,'--check'],check=True)
    subprocess.run([sys.executable,HERE/'selection.py','--check'],check=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('directory',type=Path)
    verify(cli.parse_args().directory.resolve())
