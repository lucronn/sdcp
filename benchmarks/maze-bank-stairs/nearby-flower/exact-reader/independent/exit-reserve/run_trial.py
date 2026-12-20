"""Play a single registered notebook. The evidence worker retains original branch pictures."""
from argparse import Namespace
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import sys
import time

import practice_notebook as practice

IDS = {'two':'cec6567da3bb12ab7e2bc3113ac48a00bb1bf5a7d78cf19af5b86eb02c5e6210',
       'three':'b76bfebddafea722216fa3936144957c9f6bf9de61d46a486ce57e973400850a'}


def play(label, book, output, official, baseline):
    identity = sha256(book.read_bytes()).hexdigest()
    assert identity == IDS[label]
    prior = {r['frame']:r for r in map(json.loads,baseline.read_text().splitlines())}
    class Pictures(practice.Observations):
        branch = None
        first_life = True
        last_seen = None

        def record(self, log, packet, reply, elapsed_ms):
            super().record(log,packet,reply,elapsed_ms)
            frame, pic = packet['frame'],packet['image']
            parent = prior.get(frame)
            if (self.branch is None and parent and parent['image_sha256'] == sha256(pic).hexdigest()
                    and (parent['tool'],parent['params']) != (reply.get('tool'),reply.get('params') or {})):
                self.branch = frame
                if self.last_seen:
                    f, jpeg = self.last_seen
                    (self.folder/f'branch-{f}.jpg').write_bytes(jpeg)
            if self.branch and self.branch<=frame<=self.branch+100:
                (self.folder/f'branch-{frame}.jpg').write_bytes(pic)
            if self.first_life and self.last_hud and self.last_hud[1]['frame']==frame:
                hud = self.last_hud[1]
                if 11<=hud['floor']<=16:
                    dest = self.folder/f"first-room-{hud['floor']}.jpg"
                    if not dest.exists():
                        dest.write_bytes(pic)
                if hud['battery']==0:
                    self.first_life=False
            self.last_seen = frame,pic

    practice.Observations=Pictures
    job = dict(label=label,notebook=identity,start_ns=time.monotonic_ns(),host='mac',date='2026-11-11')
    logpath = output.with_suffix('.job.json')
    assert not output.exists() and not logpath.exists()
    logpath.write_text(json.dumps(job))
    try:
        args = Namespace(notebook=book,output=output,games='blarglike',minutes=10,
                         practice_date=date(2026,11,11),reuse_tool_catalog=True,maze_motion=True,hash_frames=True)
        with practice.official_dataset(official) as dataset:
            practice.practice(args,dataset)
    except BaseException:
        job['exit']=1
        raise
    else:
        job['exit']=0
    finally:
        job['end_ns']=time.monotonic_ns()
        logpath.write_text(json.dumps(job,indent=2)+'\n')


if __name__=='__main__':
    play(sys.argv[1],*(Path(a).resolve() for a in sys.argv[2:]))
