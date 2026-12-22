"""Run the longer paired races and three stock games on one fresh Linux worker."""
from argparse import ArgumentParser
from datetime import date
from pathlib import Path
import json
import os
import platform
import subprocess
import sys
import time
from types import SimpleNamespace

from run import HERE, ORDER, SOURCE, digest, game, prepare, read


ROADS=[('long-a','release'),('long-a','trial'),('long-e','trial'),('long-e','release')]
STOCK=[('blarglike','release'),('blarglike','trial'),('cavebots','trial'),('cavebots','release'),
       ('asteroid_capitalist','release'),('asteroid_capitalist','trial')]


def stock(root, name, role):
    kit=root/'kit'
    sys.path[:0]=[str(root/role),str(kit),str(HERE.parent/'visible-cap')]
    os.environ.update(GGA_ROOT=str(kit),GGA_HEADLESS='1',GGA_GAMES=name,GGA_MINUTES='.5')
    from race_packets import Recorder
    from kaggle_evaluation import gga_gateway
    import practice_notebook as practice

    recorder=Recorder()
    original=gga_gateway.GGAGateway._observation_request
    def observe(gateway,packet,catalog):
        recorder.observe(packet,catalog)
        return original(gateway,packet,catalog)
    out=root/(name+'-'+role)
    gga_gateway.GGAGateway._observation_request=observe
    try:
        practice.practice(SimpleNamespace(games=name,minutes=.5,notebook=root/(role+'.ipynb'),output=out,
                                          practice_date=date(2026,7,23),hash_frames=True),kit)
    finally:
        gga_gateway.GGAGateway._observation_request=original
        if out.is_dir():
            (out/'pictures').mkdir()
            for key,data in recorder.pictures.items():
                (out/'pictures'/(key+'.jpg')).write_bytes(data)
            with (out/'packets.jsonl').open('w') as log:
                for row in recorder.rows:
                    log.write(json.dumps(row,separators=(',',':'))+'\n')


def capture(root):
    pins=prepare(root)
    schedule=[]
    for name,role in ROADS+STOCK:
        start=time.monotonic_ns()
        with (root/(name+'-'+role+'.log')).open('x') as log:
            subprocess.run([sys.executable,__file__,root,'--game',name,role],stdout=log,stderr=subprocess.STDOUT,check=True)
        schedule.append(dict(name=name,role=role,start=start,end=time.monotonic_ns()))
        print('Finished',name,role,flush=True)
    assert all(digest(root/'kit'/n)==h for n,h in pins['files'].items())
    host=dict(system=platform.system(),arch=platform.machine(),kit=pins['commit'],files=len(pins['files']),
              source=SOURCE,builds=read(HERE/'builds.json'),github_run=os.environ.get('GITHUB_RUN_ID'),schedule=schedule)
    (root/'host.json').write_text(json.dumps(host,indent=2)+'\n')


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('--game',nargs=2)
    a=p.parse_args()
    root=a.root.resolve()
    if not a.game:
        capture(root)
    elif a.game[0].startswith('long-'):
        game(root,*a.game,minutes=2,seed={'long-a':314159,'long-e':173205}[a.game[0]])
    else:
        stock(root,*a.game)
