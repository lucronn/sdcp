"""Audit both the outgoing keys and every pictured first-life result in the second-refill experiment."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import polars as pl

from probe import HERE, build_case, read
from probe_results import parsed,timeline
from second_refill import CASES,SAMPLES,intervention
from pair import inspect


def check(folder,base,source,case):
    sys.path[:0]=[str(source/'player'),str(source/'kit')]
    from agent import track_image
    from race_score import read_race_score
    identity=read(folder/'identity.json')
    assert sha256((source/'player'/'agent.py').read_bytes()).hexdigest()==identity['agent']
    assert sha256((source/'player.ipynb').read_bytes()).hexdigest()==identity['notebook']
    receipt=read(folder/'practice.json')
    assert receipt['source_sha256']==identity['agent'] and receipt['notebook_sha256']==identity['notebook']
    assert receipt['racing_opening']['layout_sha256']==read(base/'practice.json')['racing_opening']['layout_sha256']
    official,=read(folder/'gga_run_details.json')['per_game_results']
    saved,=pl.read_parquet(folder/'submission.parquet').to_dicts()
    assert receipt['gateway_row']==saved and official['score']==receipt['raw_score']
    assert official['status']=='ok' and official['elapsed_s']==40 and official['picture_stats']['drawn']==800
    assert official['steps']==official['cadence_stats']['replies']==199
    assert not any((receipt['agent_errors'],receipt['wall_capped_s'],official['action_errors'],official['dropped'],
                    official['cadence_stats']['refused'],official['render_stats']['input_timeouts']))
    replay=inspect(folder,'player',True,builds={'player':identity})
    assert replay['matches']==199
    src={r['frame']:r for r in parsed(base,'turns.jsonl')}
    turns={r['frame']:r for r in parsed(folder,'turns.jsonl')}
    assert sorted(turns)==list(range(4,800,4))
    native=timeline(parsed(folder,'packets.jsonl'))
    prior=timeline(parsed(base,'packets.jsonl'))
    assert sorted(native)==list(range(1,797))
    cutoff=min(CASES[case]) if CASES[case] else max(src)+1
    end=cutoff+4 if CASES[case] else max(prior)
    matching=sum(native[t]==prior[t] for t in range(1,end+1))
    commands={t:[v['tool'],v['params']] for t,v in turns.items()}
    original={t:[v['tool'],v['params']] for t,v in src.items()}
    before=[t for t in turns if t<cutoff]
    same=sum(commands[t]==original[t] for t in before)
    pictures={}
    for t,key in native.items():
        raw=(folder/'pictures'/(key+'.jpg')).read_bytes()
        assert sha256(raw).hexdigest()==key
        pictures[t]=read_race_score(track_image(raw))
    crashes=[t for t in sorted(native) if t-1 in native and pictures[t-1][0]=='racing' and pictures[t][0]=='menu']
    assert len(crashes)==len(receipt['racing']['completed_scores'])
    probes={}
    for t in CASES[case]:
        key=turns[t]['image_sha256']
        probes[str(t)]=dict(expected_picture=SAMPLES[t][0],actual_picture=key,
                            hit=key==SAMPLES[t][0],original=original[t],changed=commands[t])
    return dict(decisions=199,replayed=replay['matches'],prefix_controls=len(before),matching_controls=same,
                prefix_pictures=end,matching_pictures=matching,substitutions=probes,crash_frames=crashes,
                cards=receipt['racing']['completed_scores'],first_life=pictures[crashes[0]][1] if crashes else None,
                scene_at_358=list(pictures[358]),final=list(pictures[max(native)]))


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path);cli.add_argument('original_short',type=Path);cli.add_argument('stage_or_player',type=Path)
    cli.add_argument('--case',choices=CASES);cli.add_argument('--check',action='store_true')
    a=cli.parse_args()
    if a.case:
        print(json.dumps(check(a.root.resolve(),a.original_short.resolve(),a.stage_or_player.resolve(),a.case)))
    else:
        result={}
        with TemporaryDirectory() as scratch:
            for case in CASES:
                folder=a.root.resolve()/case/case
                source=Path(scratch)/case
                build_case(a.stage_or_player.resolve(),source,case,intervention)
                base=a.original_short.resolve() if case=='control' else a.root.resolve()/'control'/'control'
                report=subprocess.check_output([sys.executable,__file__,folder,base,source,'--case',case],text=True)
                result[case]=json.loads(report)
        dest=HERE/'second-results.json'
        if a.check:assert read(dest)==result
        else:dest.write_text(json.dumps(result,indent=2)+'\n')
        print({k:(v['crash_frames'],v['first_life']) for k,v in result.items()})
