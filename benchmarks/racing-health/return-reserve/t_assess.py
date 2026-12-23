"""Test which full race each of the crossed road T policies reproduces."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from races import HERE
from assess import parsed,read,save,steering,cards
from t_switch import CASES,entrant


def keys_at(folder,tick):
    packet=next((p for p in parsed(folder,'packets.jsonl') if p['frame']==tick+4),None)
    if not packet or not (packet.get('last_action') or {}).get('ok'):
        return None
    return [next((step['keys'] for step in packet['program'] if step['start_frame']<=n<step['end_frame']),[])
            for n in range(tick+4,tick+8)]


def crossings(root,players):
    paired=root/'linux/t'
    originals=read(HERE/'results.json')['races']['t']
    target=read(HERE/'archived.json')['t']['first']
    tick=target['frame']
    labels=HERE/'t-card-labels.json'
    used=set()
    outcomes={}
    with TemporaryDirectory() as tmp:
        for case,(parent,other) in CASES.items():
            recording=root/'t-switches'/case
            race=recording/'t-player'
            base=Path(tmp)/case
            identity=entrant(base,players,case)
            assert identity==read(recording/'identity.json')
            stage=read(recording/'stage.json')
            assert stage['notebook']==read(HERE/'builds.json')['release']['notebook'] and stage['verified_files']==102
            result=json.loads(subprocess.check_output([sys.executable,HERE/'assess.py','--row',race,base/'entrant/player',
                      players/'kit',recording/'identity.json','player',labels]))
            assert result['seed']==107043 and result['drawn']==2400 and result['layout']==originals[parent]['layout']
            used.update(card['score_crop'] for card,_ in cards(race))
            paths={role:steering(paired/('t-'+role),race) for role in ('release','trial')}
            actual=next((r for r in parsed(race,'turns.jsonl') if r['frame']==tick),{})
            expected=keys_at(paired/('t-'+other),tick)
            outgoing=keys_at(race,tick)
            paths_to_parent=paths[parent]
            applied=bool(actual.get('image_sha256')==target['image'] and [actual.get('tool'),actual.get('params')]==target[other])
            exact=bool(paths_to_parent['first_different_request']==tick and paths_to_parent['matched_prior_pictures']>=tick+4)
            outcomes[case]=dict(race=result,comparison=paths,request=tick,substituted=applied,
                prefix_through_effect=exact,accepted_keys=outgoing,matched_queue=expected is not None and outgoing==expected)
    assert set(read(labels))==used
    return outcomes


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('players',type=Path)
    p.add_argument('--check',action='store_true');a=p.parse_args()
    out=crossings(a.root.resolve(),a.players.resolve())
    if a.check:assert read(HERE/'t-results.json')==out
    else:save(HERE/'t-results.json',out)
    print({k:(v['race']['best'],v['race']['crashes'],v['race']['first_life'],v['substituted'],v['matched_queue']) for k,v in out.items()})
