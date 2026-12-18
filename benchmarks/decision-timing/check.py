"""Reconcile the participant and gateway receipts independently. Python standard library only."""
import gzip
import json
import math
from pathlib import Path
from statistics import median
import sys

ROOT = Path(__file__).resolve().parent
NOTEBOOK = 'e5f1a08187ea800db171857f0a3f55d4298381e48899a98ef732ae4322d9c493'
SOURCE = '94d88cd83f41c748a42dd572235dbd4417532483266c5ddfb1c740c702bf4edc'


def metrics(values):
    values = sorted(values)
    return dict(median=round(median(values), 3), p95=round(values[math.ceil(.95*len(values))-1], 3),
                max=round(values[-1], 3))


def episode(raw, sample, enabled):
    receipt = sample['practice']
    assert (receipt['notebook_sha256'],receipt['source_sha256']) == (NOTEBOOK,SOURCE)
    rows, joined = sample['turns'], sample['decisions']
    frames = [r['frame'] for r in rows]
    assert len(rows)==receipt['steps'] and receipt['game_s']==30 and rows
    assert all(receipt[k]==0 for k in ('dropped','agent_errors','refused'))
    assert receipt['wall_capped_s'] is None
    assert frames==sorted(set(frames))
    assert all(r['seconds']==r['frame']/20 for r in rows)
    assert all(r['grid_frames']==4 for r in rows if 'grid_frames' in r)
    cadence = sample['cadence']
    assert cadence['replies']==len(rows) and cadence['refused']==cadence['dropped']==0
    grid = set(range(4, 600, 4))
    assert set(frames)<=grid
    result = dict(game=receipt['game'], calls=len(rows), missing_grid_frames=sorted(grid-set(frames)),
                  relay_ms=metrics([r['relay_ms'] for r in rows]))
    if not enabled:
        assert joined is None and 'decision_timing' not in receipt
        return result
    assert len(joined)==len(rows)==receipt['decision_timing']['paired_calls']
    for i, (r, j) in enumerate(zip(rows, joined, strict=True)):
        e=raw[i]
        assert e['frame']==r['frame'] and e['seconds']==r['seconds'] and e['ok'] is True
        assert j==dict(e, relay_ms=r['relay_ms'])
        assert 0<=e['agent_wall_ns']<=round(r['relay_ms']*1e6)+500 and e['agent_thread_cpu_ns']>=0
    def details(j):
        return dict(frame=j['frame'], relay_ms=j['relay_ms'], agent_wall_ms=round(j['agent_wall_ns']/1e6,3),
                    thread_cpu_ms=round(j['agent_thread_cpu_ns']/1e6,3))
    result.update(agent_wall_ms=metrics([j['agent_wall_ns']/1e6 for j in joined]),
                  thread_cpu_ms=metrics([j['agent_thread_cpu_ns']/1e6 for j in joined]),
                  other_relay_ms=metrics([j['relay_ms']-j['agent_wall_ns']/1e6 for j in joined]),
                  slowest_relay=details(max(joined,key=lambda j:j['relay_ms'])),
                  frame_484=next((details(j) for j in joined if j['frame']==484),None))
    return result


def main():
    runs={}
    sources={}
    for label, enabled, games in (('mac-default',False,['cavebots']),('mac-profile',True,['cavebots']),
                                  ('linux-circuit',True,['cavebots','off_line'])):
        data=json.loads(gzip.decompress((ROOT/(label+'.json.gz')).read_bytes()))
        assert [s['practice']['game'] for s in data['episodes']]==games
        raw=data['server']
        assert (raw is not None)==enabled
        offset=0
        for sample in data['episodes']:
            game=sample['practice']['game']
            sources[label,game]=sample['turns']
            runs[label+'/'+game]=episode(raw[offset:] if enabled else [], sample, enabled)
            offset+=len(sample['turns'])
        assert not enabled or offset==len(raw)
    def indexed(label):
        return {r['frame']:r for r in sources[label,'cavebots']}
    a,b=indexed('mac-default'),indexed('mac-profile')
    common=sorted(a.keys()&b.keys())
    pairs=dict(shared_frames=len(common),same_jpeg=sum(a[f]['image_sha256']==b[f]['image_sha256'] for f in common),
               same_action=sum((a[f]['tool'],a[f]['params'])==(b[f]['tool'],b[f]['params']) for f in common))
    original = (Path(sys.argv[1]) if len(sys.argv)>1 else
                ROOT.parent/'racing-health/circuits/linux/cavebots.jsonl.gz')
    with gzip.open(original, 'rt') as archive:
        turns = list(map(json.loads, archive))
    ix = next(i for i,r in enumerate(turns) if r['frame']==484)
    slow, following = turns[ix:ix+2]
    assert slow['tool']=='skip' and slow['relay_ms']==159.475 and following['frame']==492
    assert following['previous']['received_frame']==488 and all('agent_wall_ns' not in r for r in turns)
    historical = dict(frame=484, relay_ms=slow['relay_ms'], next_observation=following['frame'],
                      agent_wall_ms=None)
    return dict(notebook=NOTEBOOK,runs=runs,mac_profile_vs_default=pairs,earlier_linux_run=historical)


if __name__=='__main__':
    print(json.dumps(main(), indent=2))
