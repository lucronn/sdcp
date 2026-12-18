"""Bind an ordinary practice run to the extracted participant, gateway, score row and every turn."""
from hashlib import sha256
import gzip
import json
from pathlib import Path
import sys

import polars as pl


def read(p):
    return json.loads(p.read_bytes())


def capture(project, folder, output, check_installed):
    r=read(folder/'practice.json')
    verified=read(folder/'notebook/listening.json')
    assert verified['notebook_sha256']==r['notebook_sha256']
    assert sha256((folder/'notebook/agent.py').read_bytes()).hexdigest()==r['source_sha256']
    game,=read(folder/'gga_run_details.json')['per_game_results']
    assert (game['game_id'],game['status'],game['steps'])==('blarglike','ok',r['steps'])
    parquet=pl.read_parquet(folder/'submission.parquet').to_dicts()
    assert parquet==[r['gateway_row']]
    rows=[json.loads(line) for line in (folder/'turns.jsonl').read_bytes().splitlines()]
    assert len(rows)==r['steps'] and not any(r[k] for k in ('refused','dropped','agent_errors'))
    if check_installed:
        assert r['wall_capped_s'] is None and r['game_s']==60*r['minutes']
    compact=[{k:row.get(k) for k in ('frame','seconds','tool','params','image_sha256','image_bytes','hud','grid_frames','previous','maze_tiles','terrain_corrections','terrain_pictures')} for row in rows]
    by={row['frame']:row for row in compact}
    photographs=set()
    for row in compact:
        for item in row['terrain_pictures'] or []:
            key=item['sha256']
            assert key==by[item['frame']]['image_sha256']
            assert sha256((folder/'terrain-pictures'/(key+'.jpg')).read_bytes()).hexdigest()==key
            photographs.add(key)
    assert {f.stem for f in (folder/'terrain-pictures').glob('*.jpg')}==photographs
    registry=project/'runs/verified-notebooks'
    selected=None
    if check_installed:
        selected=sha256((registry/'current.ipynb').read_bytes()).hexdigest()
        assert selected==r['notebook_sha256'] and any(row['terrain_corrections'] for row in compact)
        assert 'maze_motion' in r and photographs
    fields=('game','minutes','game_s','rendering','practice_date','displayed_peak','steps','refused','dropped','agent_errors','wall_capped_s',
            'gateway_row','notebook_sha256','source_sha256')
    audit=dict(receipt={k:r[k] for k in fields},parquet=parquet,selected=selected,turns=compact,
               retained_pictures=len(photographs))
    times=folder/'decision-timings.jsonl'
    if times.is_file():
        clocks=[json.loads(s) for s in times.read_bytes().splitlines()]
        for clock,row in zip(clocks,rows,strict=True):
            assert clock['ok'] and (clock['frame'],clock['seconds'],clock['relay_ms'])==(row['frame'],row['seconds'],row['relay_ms'])
        audit['timings']=clocks
    output.write_bytes(gzip.compress(json.dumps(audit,separators=(',',':')).encode(),mtime=0))
    print(folder.name,r['steps'],r['displayed_peak'],sum(len(t['terrain_corrections'] or []) for t in compact))


if __name__=='__main__':
    capture(*map(Path,sys.argv[1:4]),len(sys.argv)>4 and sys.argv[4]=='installed')
