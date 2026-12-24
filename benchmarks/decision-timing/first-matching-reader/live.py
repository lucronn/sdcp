"""Time two fresh notebook processes serially on the April organizer camera."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess
import sys

HERE=Path(__file__).resolve().parent
BENCH=HERE.parents[1]
sys.path.insert(0,str(BENCH/'moving-lanes/transfer/decision-clock'))
from full_game import PARENT, prepare, record

TRIAL='5898db14e4b316c6aff796ada516a29fbbda87281f331b0bc5199e939b430b29'
COURSE=('2029-04-20','bay-width-2029-04-20')


def play(root, order):
    source, released, kit=prepare(root,False)
    candidate=root/'first-reader.ipynb'
    subprocess.run(['patch','-p1','-i',str(HERE/'reader.patch')],cwd=source,check=True)
    subprocess.run([sys.executable,'build_submission.py',candidate],cwd=source,check=True)
    assert sha256(candidate.read_bytes()).hexdigest()==TRIAL
    books={'release':released,'trial':candidate}
    evidence=root/'routing'
    evidence.mkdir()
    roles=('release','trial') if order=='ab' else ('trial','release')
    for role in roles:
        destination=root/role
        destination.mkdir()
        record(destination,role,source,books[role],kit,*COURSE,1.5)
    # Finish both timed games before starting any archival work.
    for role in roles:
        game=root/role/'cameras'/role
        compact=evidence/(role+'.camera.tar.zst')
        with (evidence/(role+'-storage.json')).open('w') as report:
            subprocess.run([sys.executable,BENCH/'unfamiliar-paddle/camera-storage/pack.py',
                            '--restart',game,compact],check=True,stdout=report)
    host=dict(order=roles,platform=platform.platform(),python=platform.python_version(),
              release=PARENT['notebook'],trial=TRIAL)
    (evidence/'runner.json').write_text(json.dumps(host,indent=2)+'\n')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path)
    cli.add_argument('order',choices=('ab','ba'))
    args=cli.parse_args()
    play(args.root.resolve(),args.order)
