"""Rebuild the two notebooks and repeat all seven scores from the archived camera packets."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from urllib.request import urlopen

from pair import COURSES, STUDY, build, read
from run import digest


def unpack_archive(item, archive, folder):
    assert archive.stat().st_size==item['bytes'] and digest(archive)==item['sha256']
    folder.mkdir()
    with subprocess.Popen(['zstd','-dc',archive],stdout=subprocess.PIPE) as decoder:
        with tarfile.open(fileobj=decoder.stdout,mode='r|') as compressed:
            compressed.extractall(folder,filter='data')
        while decoder.stdout.read(65536):
            pass
        if decoder.wait():
            raise ValueError(f'Truncated archive: {archive.name}')


def verify(root, archives):
    root.mkdir(parents=True,exist_ok=False)
    sources = root/'players'
    build(sources)
    for road in COURSES:
        item = read(STUDY/'archives.json')[road]
        archive = (archives or root)/(road+'.tar.zst')
        if archives is None:
            with urlopen(item['url'],timeout=120) as response, archive.open('wb') as output:
                while chunk := response.read(1024*1024):
                    output.write(chunk)
        folder = root/road
        unpack_archive(item, archive, folder)
        for name in ('kit','release','trial'):
            (folder/name).symlink_to(sources/name,target_is_directory=True)
        for role in ('release','trial'):
            audit = road=='e'
            result = folder/(role+('-audit.json' if audit else '-result.json'))
            original = read(STUDY/'e-audit.json')[role] if audit else read(result)
            subprocess.run([sys.executable,STUDY/'pair.py',folder,road,'--audit' if audit else '--verify',role],check=True)
            assert read(result)==original
        print(road,'verified',flush=True)
    subprocess.run([sys.executable,STUDY/'results.py',root,'--check'],check=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('--local-archives',type=Path)
    a=p.parse_args()
    verify(a.root.resolve(),a.local_archives.resolve() if a.local_archives else None)
