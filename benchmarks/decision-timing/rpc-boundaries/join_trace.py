"""Join two timestamp journals and an original organizer action ledger by frame and clock."""
from copy import deepcopy
import gzip
import json
from pathlib import Path
import sys

KEYS=('request_start','request_done','predict_start','client_send','server_enter','observation_start',
      'observation_done','agent_start','agent_done','server_return','client_return','predict_done')
NAMES=('request_preparation','gateway_before_predict','client_before_send','client_send_to_server_handler',
       'server_before_observation','rebuild_observation','before_agent','agent','after_agent_on_server',
       'server_return_to_client','client_after_return')
GATEWAY=set(KEYS[:4]+KEYS[-2:])
def join(bundle):
    clocks=bundle['clocks']
    a,b=clocks['gateway'],clocks['notebook']
    assert a['role']=='gateway' and b['role']=='notebook' and a['pid']!=b['pid']
    assert all(a[k]==b[k] for k in ('session','host','implementation','monotonic')) and a['monotonic']
    turns=bundle['turns']; rows=[]
    assert turns and bundle['receipt']['steps']==len(turns)
    previous=-1
    for i,(g,n,t,inner) in enumerate(zip(bundle['gateway'],bundle['notebook'],turns,bundle['agent'],strict=True)):
        assert g['frame']==n['frame']==t['frame']==inner['frame'] and g['frame']>previous
        assert g['seconds']==n['seconds']==t['seconds']==inner['seconds'] and inner['ok']
        assert not any('duplicate' in z for z in (n,g))
        times=[(g if key in GATEWAY else n)[key] for key in KEYS]
        assert all(type(w) is int and type(c) is int and w>=0 and c>=0 for w,c in times)
        values=[later[0]-early[0] for early,later in zip(times,times[1:])]
        assert all(ns>=0 for ns in values) and sum(values)==times[-1][0]-times[0][0]
        assert values[7]<=inner['agent_wall_ns'] and sum(values)<=int((t['relay_ms']+.001)*1e6)
        cpu={}
        for j,name in enumerate(NAMES):
            if (KEYS[j] in GATEWAY)==(KEYS[j+1] in GATEWAY):
                duration=times[j+1][1]-times[j][1]
                assert duration>=0
                cpu[name]=duration
        missing=[] if i+1==len(turns) else list(range(t['frame']+4,turns[i+1]['frame'],4))
        rows.append(dict(frame=t['frame'],milliseconds={k:round(ns/1e6,3) for k,ns in zip(NAMES,values)},
                         same_thread_cpu_ms={k:round(ns/1e6,3) for k,ns in cpu.items()},
                         total_ms=round(sum(values)/1e6,3),missing_after=missing,
                         next_receipt=None if i+1==len(turns) else turns[i+1]['previous']))
        previous=t['frame']
    schedule=set(range(4,600,4)); frames={r['frame'] for r in rows};assert frames<=schedule
    return dict(decisions=len(rows),missing=sorted(schedule-frames),rows=rows)
def load(path):
    return json.loads(path.read_text())
def lines(path):
    return list(map(json.loads,path.read_text().splitlines()))
def main(run,output,*,game='off_line'):
    trace=run.parent/(run.name+'-trace')
    receipt=load(run/'practice.json')
    assert receipt['game']==game and receipt['game_s']==30 and not any(receipt[k] for k in ('agent_errors','dropped','refused','wall_capped_s'))
    turns=[{k:r[k] for k in ('frame','seconds','tool','params','previous','image_sha256','relay_ms')} for r in lines(run/'turns.jsonl')]
    clocks={k:load(trace/(k+'-clock.json')) for k in ('gateway','notebook')}
    assert clocks['notebook']['pid']==load(run/'notebook/listening.json')['pid']
    # Preserve the common clock-domain proof without publishing a machine name.
    assert clocks['notebook']['host']==clocks['gateway']['host']
    import hashlib
    for clock in clocks.values():clock['host']=hashlib.sha256(clock['host'].encode()).hexdigest()
    summary={k:receipt[k] for k in ('game','game_s','steps','notebook_sha256','agent_errors','refused','dropped','wall_capped_s')}
    for key in ('practice_score','racing'):
        if key in receipt:
            summary[key]=receipt[key]
    data=dict(clocks=clocks,turns=turns,agent=lines(run/'decision-timings.jsonl'),
              receipt=summary,
              gateway=lines(trace/'gateway.jsonl'),notebook=lines(trace/'notebook.jsonl'))
    result=join(data)
    for failure in ('missing','extra','cross-session','inverted','wrong_frame'):
        bad=deepcopy(data)
        if failure=='missing':bad['notebook'].pop()
        if failure=='extra':bad['gateway'].append(dict(bad['gateway'][-1]))
        if failure=='cross-session':bad['clocks']['notebook']['session']+='x'
        if failure=='inverted':bad['notebook'][0]['server_enter'][0]=bad['gateway'][0]['client_send'][0]-1
        if failure=='wrong_frame':bad['notebook'][0]['frame']+=1
        try:join(bad)
        except (AssertionError,ValueError):pass
        else:raise AssertionError('Invalid evidence accepted: '+failure)
    output.write_bytes(gzip.compress(json.dumps(data,separators=(',',':')).encode(),mtime=0))
    print('joined',result['decisions'],'missing',result['missing'],'slowest',max(result['rows'],key=lambda x:x['total_ms']))
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
