"""Independently read the two local race clocks and the first changed control."""
from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import sys

from run import HERE, read


def local_result(root, sources):
    sys.path.insert(0,str(sources/'release'))
    from agent import track_image
    from race_score import read_race_score,read_racing_line
    results={}
    choices={}
    for role,dirname in [('release','mac-a'),('trial','a-trial')]:
        folder=root/dirname
        receipt=read(folder/'practice.json')
        assert receipt['notebook_sha256']==read(HERE/'builds.json')[role]['notebook']
        if role=='trial':
            assert receipt['practice_racing_layout']['seed']==314159
        assert receipt['racing_opening']['layout_sha256']=='902b94dd2b40b1fc1c0112f3968bd66f7b3e2767c22c505dd1bb4d06b07a47c0'
        turns=[json.loads(line) for line in (folder/'turns.jsonl').read_bytes().splitlines()]
        packets=read(folder/'pictures.json') if role=='release' else [
            json.loads(line) for line in (folder/'packets.jsonl').read_bytes().splitlines()]
        frame_keys={}
        for packet in packets:
            for t,key in packet.get('recent',packet.get('frames',[])):
                f=round(t*20)
                assert f not in frame_keys or key==frame_keys[f]
                frame_keys[f]=key
        assert sorted(frame_keys)==list(range(1,597))
        @lru_cache(maxsize=8)
        def board(tick):
            raw=(folder/'pictures'/(frame_keys[tick]+'.jpg')).read_bytes()
            assert sha256(raw).hexdigest()==frame_keys[tick]
            return track_image(raw)
        purple=[f for f in range(340,377) if read_racing_line(board(f))=='purple']
        back=next(t for t in range(purple[0]+1,377) if read_racing_line(board(t))=='green')
        final=read_race_score(board(596))[1]
        assert final==receipt['racing']['ongoing_score']
        official,=read(folder/'gga_run_details.json')['per_game_results']
        assert official['status']=='ok' and official['cadence_stats']['replies']==len(turns)==149
        assert not (official['dropped'] or official['action_errors'] or official['cadence_stats']['refused'])
        assert official['picture_stats']['drawn']==600
        results[role]=dict(final=final,first_back=back,purple_frames_near_refill=len(purple),turns=len(turns))
        choices[role]=turns
    for a,b in zip(choices['release'],choices['trial'],strict=True):
        assert a['image_sha256']==b['image_sha256']
        if (a['tool'],a['params'])!=(b['tool'],b['params']):
            results['first_changed_move']=dict(frame=a['frame'],image=a['image_sha256'],release=[a['tool'],a['params']],
                                               trial=[b['tool'],b['params']])
            break
    return results


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    for name in ('races','sources','output'):
        parser.add_argument(name,type=Path)
    a=parser.parse_args()
    a.output.write_text(json.dumps(local_result(a.races,a.sources),indent=2)+'\n')
