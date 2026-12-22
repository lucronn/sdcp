"""Replay the same released picture and receipt stream up to the first different action."""
from argparse import ArgumentParser
from io import BytesIO
import gzip,json,tarfile
from pathlib import Path
import sys
from types import SimpleNamespace

def replay(source, archive):
    sys.path.insert(0,str(source.resolve()))
    import agent
    from minefield import Minefield
    player=Minefield()
    with tarfile.open(fileobj=BytesIO(gzip.decompress(archive.read_bytes())),mode='r:') as tar:
        packets=json.load(tar.extractfile('pictures.json'))
        turns=[json.loads(l) for l in tar.extractfile('turns.jsonl')]
        info = packets[0]['info']
        for index,(pic,act) in enumerate(zip(packets,turns,strict=True)):
            info = pic['info'] or info
            obs=SimpleNamespace(frame=pic['frame'],info=info,image=tar.extractfile('pictures/'+pic['image']+'.jpg').read(),last_action=act['previous'])
            move=player.decide(obs,agent.slide_number)
            prev=(act['tool'],act['params'])
            if move!=prev:
                return dict(matches=index,frame=obs.frame,seconds=pic['seconds'],picture=pic['image'],previous=prev,chosen=move,
                            opening_flag_total=getattr(player,'flag_total',None),printed=getattr(player,'balance',None),
                            covered=player.board.count(-1) if player.board else None,flags=sorted(player.flags or []),button=player.button)
    return dict(matches=len(turns),difference=None)

if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('source',type=Path);cli.add_argument('archive',type=Path)
    a=cli.parse_args()
    print(json.dumps(replay(a.source,a.archive),indent=2))
