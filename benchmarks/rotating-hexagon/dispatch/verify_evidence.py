"""Reconstruct the published dispatch comparison from the original Ubuntu artifact."""
from argparse import ArgumentParser
from hashlib import file_digest
from pathlib import Path
import shutil
import subprocess
import sys
from urllib.request import urlopen

from summarize import HERE,PUZZLE,read

sys.path.insert(0,str(PUZZLE.parent/'racing-health/visible-lookahead'))
from race_archives import unpack_archive


def verify(root):
    root.mkdir()
    records=read(HERE/'archives.json')
    package=read(HERE/'package.json')
    for key,record in records['assets'].items():
        path=root/(key+'.download')
        with urlopen(record['url'],timeout=90) as src,path.open('wb') as dest:
            shutil.copyfileobj(src,dest)
        with path.open('rb') as stream:
            assert file_digest(stream,'sha256').hexdigest()==record['sha256'] and path.stat().st_size==record['bytes']
        if key=='cameras':
            assert record['sha256']==records['ubuntu']['sha256']
            unpack_archive(record,path,root/'native')
        else:
            assert record['sha256']==package[key]
    evidence=root/'native/evidence'
    assert read(evidence/'cpu.json')==read(HERE/'ubuntu-cpu.json')
    subprocess.run([sys.executable,HERE/'summarize.py',evidence,'--check'],check=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('directory',type=Path)
    verify(cli.parse_args().directory.resolve())
