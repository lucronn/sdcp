"""Check original participant pictures, decisions and end-of-game stock receipts."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import polars as pl
from run import HERE, read
sys.path.insert(0,str(HERE.parent/'visible-cap'))
from race_packets import CATALOG, restore


def result(folder, source, role, name, *, builds=None):
    sys.path.insert(0,str(source))
    from practice_scores import practice_score
    observation=read(folder/'practice.json')
    official,=read(folder/'gga_run_details.json')['per_game_results']
    saved,=pl.read_parquet(folder/'submission.parquet').to_dicts()
    if builds is None:
        builds=read(HERE/'builds.json')
    assert observation['notebook_sha256']==builds[role]['notebook'] and observation['source_sha256']==builds[role]['agent']
    assert observation['game']==name and observation['gateway_row']==saved
    assert observation['raw_score']==official['score'] and observation['seed']==official['seed']
    score=practice_score(observation)
    assert score==observation['practice_score']
    catalog=None
    frames={}
    seen={}
    controls=[]
    turns=(folder/'turns.jsonl').read_text().splitlines()
    packets=(folder/'packets.jsonl').read_text().splitlines()
    def jpeg(key):
        if key not in seen:
            data=(folder/'pictures'/(key+'.jpg')).read_bytes()
            assert sha256(data).hexdigest()==key
            seen[key]=data
        return seen[key]
    for packet,turn in zip(map(json.loads,packets),map(json.loads,turns),strict=True):
        catalog=packet.get(CATALOG,catalog)
        obs=restore(packet,catalog,jpeg)
        assert (obs['frame'],packet['image'])==(turn['frame'],turn['image_sha256'])
        controls.append((turn['frame'],turn['tool'],turn['params']))
        for sec,key in packet['frames']:
            frames[round(sec*20)]=key
    complete=(official['status']=='ok' and official['elapsed_s']==30 and official['picture_stats']['drawn']==600
              and official['cadence_stats']['replies']==149 and sorted(frames)==list(range(1,597))
              and [c[0] for c in controls]==list(range(4,600,4)) and not any((observation['agent_errors'],
              observation['wall_capped_s'],official['action_errors'],official['dropped'],
              official['cadence_stats']['refused'],official['render_stats']['input_timeouts'])))
    return dict(complete=complete, score=score, controls=controls, frames=frames,raw=official['score'],saved=saved['score'])


def compare(root,sources,name, *, builds=None):
    r,t=[result(root/(name+'-'+role),sources/role,role,name,builds=builds) for role in ('release','trial')]
    common=len(r['frames'].keys()&t['frames'].keys())
    pictures=sum(r['frames'][k]==t['frames'].get(k) for k in r['frames'])
    controls=sum(a==b for a,b in zip(r['controls'],t['controls']))
    matched=r['score']==t['score'] and r['score']['value'] is not None and r['raw']==t['raw'] and r['saved']==t['saved']
    return dict(release=r['score'],trial=t['score'],controls=controls,camera_frames=pictures,
                complete=r['complete'] and t['complete'],passed=(r['complete'] and t['complete'] and
                controls==149 and common==pictures==596 and matched))
