"""Compare every available original picture and reply in both counterbalanced pairs."""
import argparse
import json
from pathlib import Path
from statistics import median
import sys

from live import BENCH, COURSE, PARENT, TRIAL
sys.path.insert(0,str(BENCH/'moving-lanes/transfer/decision-clock/fresh-courses'))
from audit import score_camera
from measure import records, shared


def pair(root, row_reader):
    result={}
    photos={}
    actions={}
    for role,sha in [('release',PARENT['notebook']),('trial',TRIAL)]:
        game=root/'cameras'/role
        result[role]=score_camera(game,COURSE,sha,1.5,row_reader)
        photos[role],actions[role],acks=records(game)
        turns=[json.loads(row) for row in (game/'turns.jsonl').read_bytes().splitlines()]
        first,second=turns[:2]
        assert first['frame']==4 and first['seconds']==.2 and second['previous'].get('ok')
        assert second['previous']['tool']==first['tool']
        native,=json.loads((game/'gga_run_details.json').read_bytes())['per_game_results']
        result[role].update(first_relay_ms=first['relay_ms'],first_four_photos=[photos[role][i] for i in range(1,5)],
                            first_control=actions[role][4],next_decision=second['frame'],first_receipt=second['previous'],
                            missing_frames=sorted(set(range(4,1800,4))-actions[role].keys()),
                            organizer_replies=native['cadence_stats']['replies'])
    release,trial=result['release'],result['trial']
    assert release['seed']==trial['seed']
    result['equal_opening']=release['first_four_photos']==trial['first_four_photos'] and release['first_control']==trial['first_control']
    result['controls']=shared(actions['release'],actions['trial'])
    result['photos']=shared(photos['release'],photos['trial'])
    result['order']=json.loads((root/'routing/runner.json').read_bytes())['order']
    result['frame_8_recovered']=8 in release['missing_frames'] and 8 not in trial['missing_frames']
    return result


def summary(root,row_reader):
    pairs={order:pair(root/order,row_reader) for order in ('ab','ba')}
    assert pairs['ab']['order']==['release','trial'] and pairs['ba']['order']==['trial','release']
    ms={role:median(p[role]['first_relay_ms'] for p in pairs.values()) for role in ('release','trial')}
    gain=100*(1-ms['trial']/ms['release'])
    valid=all(p['equal_opening'] and all(p[r]['status']=='ok' and p[r]['game_seconds']==90
              and not any(p[r][k] for k in ('input_timeouts','refused','dropped','agent_errors','action_errors'))
              for r in ('release','trial')) for p in pairs.values())
    return dict(pairs=pairs,median_first_relay_ms=ms,percent_saved=round(gain,2),
                registered_latency_pass=valid and gain>=20,
                times_frame_8_recovered=sum(p['frame_8_recovered'] for p in pairs.values()))


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path)
    cli.add_argument('--native-source',type=Path)
    args=cli.parse_args()
    reader=None
    if args.native_source:
        sys.path.insert(0,str(args.native_source.resolve()))
        from jpeg_rows import read_rows
        reader=read_rows
    print(json.dumps(summary(args.root,reader),indent=2))
