"""Pack the installed four-game smoke test from its ordinary practice output."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys
import polars as pl


def read(p):
    return json.loads(p.read_bytes())


def pack(run, dest):
    manifest=read(run/'practice.json')
    notebook=read(run/'notebook/listening.json')['notebook_sha256']
    agent=sha256((run/'notebook/agent.py').read_bytes()).hexdigest()
    parquet=pl.read_parquet(run/'submission.parquet').to_dicts()
    data={}
    for episode in manifest['episodes']:
        assert (episode['notebook_sha256'],episode['source_sha256'])==(notebook,agent)
        folder=run/episode['evidence_directory']
        rows=[json.loads(x) for x in (folder/'turns.jsonl').read_bytes().splitlines()]
        clocks=[json.loads(x) for x in (folder/'decision-timings.jsonl').read_bytes().splitlines()]
        assert len(rows)==episode['steps'] and episode['gateway_row'] in parquet
        turns=[]
        for row,clock in zip(rows,clocks,strict=True):
            assert clock['ok'] and (clock['frame'],clock['seconds'],clock['relay_ms'])==(row['frame'],row['seconds'],row['relay_ms'])
            assert len(row['image_sha256'])==64 and row['image_bytes']>0
            turns.append(dict(frame=row['frame'],seconds=row['seconds'],sha256=row['image_sha256'],action=[row['tool'],row['params']],
                              previous=row['previous'],relay_ms=clock['relay_ms'],agent_wall_ns=clock['agent_wall_ns']))
        fields=('game','game_s','steps','refused','dropped','agent_errors','wall_capped_s','gateway_row')
        receipt={k:episode[k] for k in fields}
        gaps=sorted(set(range(4,round(receipt['game_s']*20),4))-{t['frame'] for t in turns})
        data[receipt['game']]=dict(receipt=receipt,missing=gaps,turns=turns)
    dest.write_bytes(gzip.compress(json.dumps(dict(notebook=notebook,agent=agent,games=data,parquet=parquet),
                                              separators=(',',':')).encode(),mtime=0))
    print({k:(len(v['turns']),v['missing']) for k,v in data.items()})


if __name__=='__main__':
    pack(*map(Path,sys.argv[1:]))
