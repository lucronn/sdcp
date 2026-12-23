"""Compare original native camera bytes, control prefixes and survival for each live intervention."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import polars as pl

from probe import BATCHES, HERE, KEYS, build_case, read
from pair import inspect


def parsed(folder, name):
    return list(map(json.loads,(folder/name).read_bytes().splitlines()))


def timeline(packets):
    photos = {}
    for packet in packets:
        for seconds,key in packet['frames']:
            tick = round(seconds*20)
            assert photos.setdefault(tick,key)==key
    return photos


def check_case(folder, original, player, case):
    sys.path[:0] = [str(player/'player'),str(player/'kit')]
    from agent import track_image
    from race_score import read_race_score,read_racing_line
    identity = read(folder/'identity.json')
    assert all(sha256(path.read_bytes()).hexdigest()==identity[key] for key,path in
               (('agent',player/'player'/'agent.py'),('notebook',player/'player.ipynb')))
    report = inspect(folder,'player',replay_only=True,builds={'player':identity})
    turns = parsed(folder,'turns.jsonl')
    prior_turns = {r['frame']:r for r in parsed(original,'turns.jsonl')}
    packets = parsed(folder,'packets.jsonl')
    photos = timeline(packets)
    original_photos = timeline(parsed(original,'packets.jsonl'))
    receipt = read(folder/'practice.json')
    assert receipt['notebook_sha256']==identity['notebook'] and receipt['source_sha256']==identity['agent']
    assert receipt['racing_opening']['layout_sha256']==read(original/'practice.json')['racing_opening']['layout_sha256']
    assert receipt['practice_racing_layout']['seed']==410563
    cutoff = 396 if case=='release' else int(case.split('-')[0])
    effective = 396 if case=='release' else cutoff+4
    prior = [turn for turn in turns if case=='release' or turn['frame']<cutoff]
    same_controls = sum((r['tool'],r['params'])==(prior_turns[r['frame']]['tool'],prior_turns[r['frame']]['params']) for r in prior)
    prefix = [t for t in range(1,effective+1) if t in photos]
    same_photos = sum(photos[t]==original_photos[t] for t in prefix)
    scenes = {}
    for t,key in photos.items():
        raw=(folder/'pictures'/(key+'.jpg')).read_bytes()
        assert sha256(raw).hexdigest()==key
        board=track_image(raw)
        scene,points=read_race_score(board)
        scenes[t]=dict(scene=scene,score=points,stripe=read_racing_line(board) if scene=='racing' else None,image=key)
    crashes = sorted(t for t in scenes if t-1 in scenes and scenes[t-1]['scene']=='racing' and scenes[t]['scene']=='menu')
    official, = read(folder/'gga_run_details.json')['per_game_results']
    saved, = pl.read_parquet(folder/'submission.parquet').to_dicts()
    assert saved==receipt['gateway_row'] and receipt['raw_score']==official['score']
    assert report['matches']==len(turns)
    assert len(crashes)==len(receipt['racing']['completed_scores'])
    full = (official['status']=='ok' and official['elapsed_s']==20 and official['picture_stats']['drawn']==400
            and [r['frame'] for r in turns]==list(range(4,400,4)) and sorted(photos)==list(range(1,397))
            and not any((receipt['agent_errors'],receipt['wall_capped_s'],official['action_errors'],official['dropped'],
                         official['cadence_stats']['refused'],official['render_stats']['input_timeouts'])))
    choice = None
    if case!='release':
        pkt, = [p for p in packets if p['frame']==effective]
        assert pkt['last_action']['ok']
        keys = KEYS[case.split('-')[1]]
        programmed = [next((step['keys'] for step in pkt['program'] if step['start_frame']<=n<step['end_frame']),[])
                      for n in range(effective,effective+4)]
        assert all(sorted(k)==sorted(keys) for k in programmed)
        choice = dict(request=cutoff,first_affected_picture=effective+1,queued=programmed)
    return dict(complete=full,decision_count=len(turns),replayed=report['matches'],
                prefix_controls=len(prior),matching_controls=same_controls,prefix_photos=effective,
                matching_photos=same_photos,changed=choice,crash_frames=crashes,
                at_original_crash=scenes.get(293),final=scenes[max(scenes)],printed=receipt['racing']['completed_scores'])


def audit(root,original,stage,players):
    result = {}
    for batch,cases in BATCHES.items():
        assert read(root/batch/'stage.json')['notebook']==read(HERE/'release.json')['notebook']
        for case in cases:
            folder = root/batch/case
            built = players/case
            if not built.exists():
                build_case(stage,built,case)
            report = subprocess.check_output([sys.executable,__file__,folder,original,built,'--case',case],text=True)
            result[case]=json.loads(report)
    return result


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path)
    cli.add_argument('original',type=Path)
    cli.add_argument('stage_or_player',type=Path)
    cli.add_argument('--case')
    cli.add_argument('--check',action='store_true')
    a=cli.parse_args()
    if a.case:
        print(json.dumps(check_case(a.root.resolve(),a.original.resolve(),a.stage_or_player.resolve(),a.case)))
    else:
        with TemporaryDirectory() as tmp:
            result=audit(a.root.resolve(),a.original.resolve(),a.stage_or_player.resolve(),Path(tmp))
        path=HERE/'probe-results.json'
        if a.check:
            assert result==read(path)
        else:
            path.write_text(json.dumps(result,indent=2)+'\n')
        print({k:(v['matching_photos'],v['prefix_photos'],v['crash_frames']) for k,v in result.items()})
