"""Rebuild the registered notebooks and play each game in a fresh organizer process."""
import argparse
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
import tarfile
from urllib.request import urlopen

from courses import BOOKS, COURSES, HERE

LANES = HERE.parents[1]
BENCH = LANES.parent
sys.path.insert(0,str(LANES))
from stage_transfer import stage


def run(root, sdk):
    root.mkdir(parents=True, exist_ok=False)
    archive = root/'practice-source-v2.tar.gz'
    url = 'https://github.com/lucronn/sdcp/releases/download/ordinary-missed-reply-clocks/'
    with urlopen(url + archive.name,timeout=90) as stream:
        archive.write_bytes(stream.read())
    if sha256(archive.read_bytes()).hexdigest() != BOOKS['practice_archive']:
        raise ValueError('Wrong practice source')
    source = root/'source'
    with tarfile.open(archive) as bundle:
        bundle.extractall(source,filter='data')
    for role in ('release','trial'):
        if role == 'trial':
            subprocess.run(['patch','-p1','-i',HERE/'player.patch'],cwd=source,check=True)
        book = root/(role+'.ipynb')
        subprocess.run([sys.executable,'build_submission.py',book],cwd=source,check=True)
        if sha256(book.read_bytes()).hexdigest() != BOOKS[role]:
            raise ValueError(f'Wrong {role} notebook')
    kit = root/'kit'
    stage(sdk,root/'original-game.tar.gz',kit)
    for index,(name,(date,salt)) in enumerate(COURSES.items()):
        roles = ('release','trial') if index%2==0 else ('trial','release')
        for role in roles:
            output = root/name/'cameras'/role
            output.parent.mkdir(parents=True,exist_ok=True)
            subprocess.run([sys.executable,BENCH/'unfamiliar-paddle/play.py',source,kit,
                            root/(role+'.ipynb'),output,'crossing','--minutes','1.5',
                            '--day',date,'--seed-salt',salt],check=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('new_directory',type=Path)
    parser.add_argument('organizer_kit',type=Path)
    args = parser.parse_args()
    run(args.new_directory.resolve(),args.organizer_kit.resolve())
