"""Reconcile the four-game smoke tests with both original gateway outputs."""
import gzip
import json
from pathlib import Path


def missing_grid(path, steps):
    with gzip.open(path,'rt') as stream:
        rows=list(map(json.loads,stream))
    expected=set(range(4,600,4))
    frames=[row['frame'] for row in rows]
    assert len(frames)==steps and frames==sorted(set(frames)) and set(frames)<=expected
    return sorted(expected-set(frames))


def compare(directory, frozen):
    from submission_output import audit_file

    report = {}
    names = {'off_line','asteroid_capitalist','blarglike','cavebots'}
    for host in ('mac','linux'):
        path=directory/host
        receipt=json.loads((path/'practice.json').read_text())
        details=json.loads((path/'gga_run_details.json').read_text())
        measured={g['game_id']:g for g in details['per_game_results']}
        scores={g['game_id']:g for g in audit_file(path/'submission.parquet')['rows']}
        assert len(receipt['episodes'])==len(measured)==4
        assert set(receipt['game_order'])==set(scores)==set(measured)==names
        out=[]
        for run in receipt['episodes']:
            name=run['game']
            raw=measured[name]
            assert run['notebook_sha256']==frozen['notebook'] and run['source_sha256']==frozen['agent']
            assert run['game_s']==raw['render_stats']['game_s']==30 and run['wall_capped_s'] is None
            assert run['refused']==run['agent_errors']==run['dropped']==raw['action_errors']==raw['dropped']==0
            assert run['steps']==raw['steps'] and raw['status']=='ok'
            assert run['gateway_reading']==scores[name]['reading']=='unavailable'
            missing=missing_grid(path/(name+'.jsonl.gz'),run['steps'])
            repeat=[]
            for folder in sorted((path/'repeats').glob(name+'-*')):
                trial=json.loads((folder/'practice.json').read_text())
                redecode=audit_file(folder/'submission.parquet')['rows']
                assert trial['game']==name and trial['notebook_sha256']==frozen['notebook']
                assert trial['source_sha256']==frozen['agent'] and trial['game_s']==30
                assert trial['refused']==trial['agent_errors']==trial['dropped']==0
                assert redecode==[dict(game_id=name,score=0.0,reading='unavailable',episode_status='ok')]
                original=json.loads((folder/'gga_run_details.json').read_text())['per_game_results']
                assert len(original)==1 and original[0]['steps']==trial['steps']
                repeat.append(dict(steps=trial['steps'],missing=missing_grid(folder/'turns.jsonl.gz',trial['steps'])))
            complete=not missing or any(not value['missing'] for value in repeat)
            out.append(dict(game=name,steps=run['steps'],game_s=run['game_s'],gateway_reading=scores[name]['reading'],
                            missing=missing,repeats=repeat,complete_grid_verified=complete))
        assert {g['game'] for g in out}==names
        report[host]=out
    return report
