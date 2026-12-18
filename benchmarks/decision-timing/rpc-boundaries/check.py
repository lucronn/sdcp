"""Recalculate the complete live timing trace for each host and exercise failed joins."""
from copy import deepcopy
import gzip
import json
from pathlib import Path
from statistics import median
import sys
sys.dont_write_bytecode=True
from join_trace import join, NAMES

def report(root):
    results={}
    for host in ('mac','linux'):
        bundle=json.loads(gzip.decompress((root/(host+'-rpc.json.gz')).read_bytes()))
        r=join(bundle); steps=r['rows']
        receipt=bundle['receipt']
        assert receipt['game']=='off_line' and receipt['game_s']==30
        assert not any(receipt[k] for k in ('agent_errors','dropped','refused','wall_capped_s'))
        turns=bundle['turns']
        for current,following in zip(turns,turns[1:]):
            acknowledged=following['previous']
            assert acknowledged['ok'] and acknowledged['error'] is None
            assert acknowledged['tool']==current['tool'] and acknowledged['frame']==following['frame']
            for mark in ('received_frame','run_frame'):
                assert current['frame']<=acknowledged[mark]<=following['frame']
        for failure in ('missing','extra','cross_session','wrong_clock','inverted','wrong_frame'):
            invalid=deepcopy(bundle)
            if failure=='missing':invalid['notebook'].pop()
            if failure=='extra':invalid['gateway'].append(invalid['gateway'][-1])
            if failure=='cross_session':invalid['clocks']['notebook']['session']+='!'
            if failure=='wrong_clock':invalid['clocks']['notebook']['implementation']+='!'
            if failure=='inverted':invalid['notebook'][0]['server_enter'][0]=invalid['gateway'][0]['client_send'][0]-1
            if failure=='wrong_frame':invalid['notebook'][0]['frame']+=1
            try:join(invalid)
            except (ValueError,AssertionError):pass
            else:raise ValueError('accepted '+failure)
        results[host]=dict(decisions=r['decisions'],missing=r['missing'],acknowledged_on_next_picture=len(turns)-1,
                           notebook=receipt['notebook_sha256'],practice_score=(receipt.get('practice_score') or {}).get('value'),
                           max_by_stage={name:max(x['milliseconds'][name] for x in steps) for name in NAMES},
                           median_by_stage={name:median(x['milliseconds'][name] for x in steps) for name in NAMES},
                           slowest=sorted(steps,key=lambda x:-x['total_ms'])[:3],
                           gaps=[x for x in steps if x['missing_after']])
    assert results['mac']['notebook']==results['linux']['notebook']
    return results
if __name__=='__main__':
    root=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent
    results=report(root)
    dest=root/'rpc-results.json'
    if len(sys.argv)>2 and sys.argv[2]=='--write':
        dest.write_text(json.dumps(results,indent=2)+'\n')
    else:assert results==json.loads(dest.read_text())
    print({name:{'joined':s['decisions'],'missing':s['missing'],'max_ms':s['slowest'][0]['total_ms']} for name,s in results.items()})
