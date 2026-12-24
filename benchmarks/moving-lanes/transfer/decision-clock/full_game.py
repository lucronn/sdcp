"""Run one frozen notebook on a registered ten-minute crossing course."""
import argparse
from hashlib import sha256
from pathlib import Path
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent
LANES = HERE.parents[1]
BENCH = LANES.parent
PARENT = dict(release='pictured-disc-opening', notebook='bca3881bd79c024cc4a918f67754b10908334b49602d8b506288474e31bdea80',
              source='9db56067a7d81d2a723806d71995bd443fe0c3f9979b1c80367754b2a9545776')
TRIAL = '56f8f230af50bb92b81e8ef927f2107c9e3635c08d2ecdd1a185115fc65ab6b3'
COURSES = {
    'july': ('2027-07-23', 'open-bays-jul23'),
    'january': ('2029-01-12', 'river-proof-2029-01-12'),
    'february': ('2029-02-16', 'river-proof-2029-02-16'),
    'march': ('2029-03-23', 'river-proof-2029-03-23'),
}


def play(root, role, course='july'):
    sys.path.insert(0, str(LANES))
    from stage_transfer import stage
    base = root / 'base'
    runpy.run_path(str(BENCH/'submission-output/public-roster/hosted-linux/prepare.py'))['stage'](
        base, notebook_release=PARENT)
    source = base/'source'
    book = base/'sdcp-contest.ipynb'
    if role == 'trial':
        subprocess.run(['patch','-p1','-i',str(HERE/'player.patch')],cwd=source,check=True)
        book = root/'trial.ipynb'
        subprocess.run([sys.executable,'build_submission.py',str(book)],cwd=source,check=True)
    assert sha256(book.read_bytes()).hexdigest() == (TRIAL if role == 'trial' else PARENT['notebook'])
    kit = root/'fixture'
    stage(base/'kit',root/'original-game.tar.gz',kit)
    directory = root/'cameras'/role
    directory.parent.mkdir()
    day, salt = COURSES[course]
    subprocess.run([sys.executable,str(BENCH/'unfamiliar-paddle/play.py'),str(source),str(kit),
                    str(book),str(directory),'crossing','--minutes','10','--day',day,
                    '--seed-salt',salt],check=True)


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('role',choices=('release','trial'))
    p.add_argument('--course',choices=COURSES,default='july')
    args=p.parse_args()
    play(args.root.resolve(), args.role, args.course)
