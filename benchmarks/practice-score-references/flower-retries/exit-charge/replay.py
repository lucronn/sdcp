"""Check the candidate's first different key using the original September practice inputs."""
import argparse
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import shutil
from tempfile import TemporaryDirectory

from measure import CASES,HERE,read,unpack


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ('source','notebook','kit'):
        parser.add_argument(arg,type=Path)
    args=parser.parse_args()
    source,book,kit=[p.resolve() for p in (args.source,args.notebook,args.kit)]
    ids=read(HERE/'identity.json')
    assert sha256((source/'agent.py').read_bytes()).hexdigest()==ids['candidate_agent']
    assert sha256(book.read_bytes()).hexdigest()==ids['candidate']
    previous=HERE.parents[2]/'maze-bank-stairs/nearby-flower/exact-reader/independent/exit-reserve/short-rescue/qualification/partial-readings/replay.py'
    replay=run_path(str(previous))
    agent=replay['LOAD_PLAYER'](book,kit,source)
    with TemporaryDirectory() as tmp:
        run=Path(tmp)/'maze'
        opening=Path(tmp)/'opening'
        unpack(CASES['selected'][0],run)
        unpack(HERE.parents[1]/'september-circuit.tar.xz',opening)
        shutil.copytree(opening/'games/blarglike/opening',run/'opening',dirs_exist_ok=True)
        unpack(HERE.parent/'opening-tail.tar.xz',run)
        result=replay['replay_decisions'](agent,ids['candidate'],run,kit,11996,measure_images=True)
    assert result==read(HERE/'source-replay.json')
    print(result['matching_turns'],'matching controls; first different reply',result['frame'],result['replayed'])
