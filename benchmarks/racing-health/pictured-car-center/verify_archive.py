"""Rebuild both entrants, replay every recorded request and verify the reported results."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
from urllib.request import urlopen

from study import COURSES, HERE
from pair import build, read
from race_archives import unpack_archive
from cross_hosts import compare


def check(root, local):
    root.mkdir(parents=True,exist_ok=False)
    sources=root/'players'
    build(sources,HERE)
    manifest=read(HERE/'archives.json')
    for batch in (*COURSES,'mac-f','f-repeat'):
        road='f' if batch in ('mac-f','f-repeat') else batch
        dest=(local or root)/(batch+'.tar.zst')
        entry=manifest[batch]
        if local is None:
            with urlopen(entry['url'],timeout=120) as response, dest.open('wb') as file:
                shutil.copyfileobj(response,file)
        run=root/batch
        unpack_archive(entry,dest,run)
        for name in ('release','trial','kit'):
            (run/name).symlink_to(sources/name,target_is_directory=True)
        for role in ('release','trial'):
            audit=run/(role+'-audit.json')
            original=read(audit)
            subprocess.run([sys.executable,HERE/'study.py',run,road,'--audit',role],check=True)
            assert read(audit)==original
        print(batch,'verified',flush=True)
    assert compare(root/'f',root/'mac-f')==read(HERE/'cross-hosts.json')
    subprocess.run([sys.executable,HERE/'results.py',root,'--check'],check=True)
    subprocess.run([sys.executable,HERE/'repeat_result.py',root/'f-repeat',root/'mac-f','--check'],check=True)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path)
    cli.add_argument('--local-archives',type=Path)
    a=cli.parse_args()
    check(a.root.resolve(),a.local_archives.resolve() if a.local_archives else None)
