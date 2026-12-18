"""Read actual practice journals and score files, preserving gaps as evidence."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys
import polars as pl

run,out=map(Path,sys.argv[1:])
def read(file):
    return json.loads(file.read_text())
identity=read(run/'notebook/listening.json')['notebook_sha256']
project_hash=sha256((run/'notebook/agent.py').read_bytes()).hexdigest()
receipt=read(run/'practice.json')
parquet=pl.read_parquet(run/'submission.parquet').to_dicts()
episodes=receipt.get('episodes',[receipt])
games={}
for e in episodes:
    game=e['game']; root=run/e['evidence_directory']
    assert (e['notebook_sha256'],e['source_sha256'])==(identity,project_hash)
    turns=list(map(json.loads,(root/'turns.jsonl').read_text().splitlines()))
    times=list(map(json.loads,(root/'decision-timings.jsonl').read_text().splitlines()))
    wanted=(e['game_s'],e['steps'],len(turns),len(times))
    assert e['steps']==len(turns)==len(times) and len(turns)>0,wanted
    assert e['wall_capped_s'] is None and not any(e[k] for k in ('agent_errors','dropped','refused'))
    assert e['gateway_row'] in parquet
    compact=[]
    for t,s in zip(turns,times,strict=True):
        assert t['frame']==s['frame'] and t['seconds']==s['seconds'] and t['relay_ms']==s['relay_ms'] and s['ok']
        assert len(t['image_sha256'])==64 and t['image_bytes']>0
        compact.append(dict(frame=t['frame'],seconds=t['seconds'],sha256=t['image_sha256'],action=[t['tool'],t['params']],
                            hud=t.get('hud'),previous=t['previous'],cpu_ns=s['agent_thread_cpu_ns'],wall_ns=s['agent_wall_ns'],
                            relay_ms=t['relay_ms']))
    peak=(e.get('practice_score') or {}).get('picture')
    if peak and peak.get('image'):
        picture=root/peak['image']
        digest=sha256(picture.read_bytes()).hexdigest()
        if 'sha256' in peak: assert digest==peak['sha256']
    schedule=list(range(4,int(e['game_s']*20),4))
    gaps=sorted(set(schedule)-{t['frame'] for t in turns})
    keys=('game','seed','game_s','steps','wall_capped_s','refused','dropped','agent_errors','gateway_reading','gateway_row','rendering','practice_request_builder')
    detail={k:e[k] for k in keys}
    if 'practice_score' in e:
        detail['practice_score']=e['practice_score']
    else:
        for key in ('displayed_peak','racing','flight_earnings','cave_survival','raw_score'):
            if key in e:
                detail[key]=e[key]
    if e.get('opening_layout'):
        detail['opening_layout']=e['opening_layout']
    if 'practice_date' in e:
        detail['practice_date']=e['practice_date']
    games[game]=dict(receipt=detail,missing=gaps,turns=compact)
out.write_bytes(gzip.compress(json.dumps(dict(notebook=identity,agent=project_hash,games=games,parquet=parquet),
                                         separators=(',',':')).encode(),mtime=0))
print({g:(d['receipt']['steps'],d['missing']) for g,d in games.items()})
