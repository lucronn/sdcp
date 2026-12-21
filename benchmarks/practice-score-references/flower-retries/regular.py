"""Compare all delivered pictures, controls and score rows on the matched September short circuit."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import polars as pl
from score import HERE, compare, read, unpack, write


def circuit(archive, identity):
    result = {}
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        unpack(archive,root)
        saved=read(root/'practice.json')
        assert saved['notebook_sha256']==identity and saved['practice_date']=='2026-09-14'
        raw={r['game_id']:r for r in read(root/'gga_run_details.json')['per_game_results']}
        parquet={r['game_id']:r for r in pl.read_parquet(root/'submission.parquet').to_dicts()}
        for e in saved['episodes']:
            game=e['game']
            turns=list(map(json.loads,(root/e['evidence_directory']/'turns.jsonl').read_text().splitlines()))
            assert [t['frame'] for t in turns]==list(range(4,600,4))
            assert raw[game]['score']==e['raw_score'] is None and e['gateway_row']==parquet[game]
            assert e['steps']==raw[game]['cadence_stats']['replies']==len(turns) and e['game_s']==30
            assert e['notebook_sha256']==identity and not any(e[k] for k in ('agent_errors','refused','dropped','wall_capped_s'))
            result[game]=(turns,e['practice_score'],e['gateway_row'],e['seed'])
    assert set(result)=={'off_line','blarglike','cavebots','asteroid_capitalist'}
    return result


def report():
    ids=read(HERE/'identity.json')
    a=circuit(HERE.parent/'september-circuit.tar.xz',ids['selected'])
    b=circuit(HERE/'regular.tar.xz',ids['candidate'])
    result={}
    for game in a:
        rows,score,gateway,seed=a[game]
        moves,other,repeated,other_seed=b[game]
        comparison=compare(rows,moves)
        assert seed==other_seed
        result[game]=dict(**comparison, before=score['value'],after=other['value'],
                          same_scorecard=score==other, same_gateway=gateway==repeated,
                          qualifies=comparison['matching_prefix']==149 and score==other and gateway==repeated)
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    args=parser.parse_args()
    results=report()
    if args.write:
        write(HERE/'regular.json',results)
    else:
        assert results==read(HERE/'regular.json')
    print([(g,r['matching_controls'],r['matching_pictures'],r['qualifies']) for g,r in results.items()])
