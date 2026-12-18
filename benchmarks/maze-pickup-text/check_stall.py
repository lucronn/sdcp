"""Join a timing repeat to the exact JPEG recovered from a slow Linux decision."""
from importlib.util import module_from_spec,spec_from_file_location
import json
from check import HERE,load,packed,picture


def check():
    older=packed(HERE/'linux-installed.json.gz')
    newer=packed(HERE/'linux-repeat.json.gz')
    stages=packed(HERE/'stage-clocks.json.gz')
    assert older['receipt']['notebook_sha256']==newer['receipt']['notebook_sha256']==load(HERE/'identity.json')['candidate']
    assert newer['receipt']['game_s']==20 and newer['receipt']['wall_capped_s'] is None
    assert newer['receipt']['practice_date']==older['receipt']['practice_date']=='2026-03-11'
    assert not any(newer['receipt'][k] for k in ('agent_errors','refused','dropped'))
    module_path=HERE.parent/'decision-timing/live-maze-reader/check.py'
    spec=spec_from_file_location('maze_stage_measure',module_path)
    module=module_from_spec(spec);spec.loader.exec_module(module)
    trials={}
    for row,clock,stage in zip(newer['turns'],newer['timings'],stages['stages'],strict=True):
        assert row['frame']==clock['frame'] and clock['ok']
        timed=dict(frame=row['frame'],seconds=row['seconds'],sha256=row['image_sha256'],action=[row['tool'],row['params']],
                   wall_ns=clock['agent_wall_ns'],cpu_ns=clock['agent_thread_cpu_ns'],relay_ms=clock['relay_ms'])
        trials[row['frame']]=module.measure(stage,timed)
    index=max(range(len(older['timings'])),key=lambda i:older['timings'][i]['agent_thread_cpu_ns'])
    target=older['turns'][index]['image_sha256']
    stamp,=[s for s in stages['retained'] if s['exact_target']]
    assert stamp['sha256']==target
    raw,hud,_=picture(target)
    results=[]
    for run in (older,newer):
        i,=[j for j,r in enumerate(run['turns']) if r['image_sha256']==target]
        row,clock=run['turns'][i],run['timings'][i]
        next_frame=run['turns'][i+1]['frame']
        assert raw==row['maze_tiles'] and hud==row['hud']
        results.append(dict(frame=row['frame'],image=target,prior_image=run['turns'][i-1]['image_sha256'],
                            action=[row['tool'],row['params']],round_trip_ms=clock['relay_ms'],
                            agent_wall_ms=round(clock['agent_wall_ns']/1e6,3),agent_cpu_ms=round(clock['agent_thread_cpu_ns']/1e6,3),
                            following_missing=list(range(row['frame']+4,next_frame,4))))
    measured=trials[results[1]['frame']]
    assert stamp['frame']==results[1]['frame'] and stamp['previous_picture']==results[1]['prior_image']
    return dict(original=results[0],repeat=results[1],repeat_observations=len(trials),
                repeat_missing=sorted(set(range(4,400,4))-set(trials)),repeat_exclusive_cpu_ms={
                    k:round(pair[1]/1e6,3) for k,pair in measured['exclusive'].items()})


if __name__=='__main__':
    print(json.dumps(check(),indent=2))
