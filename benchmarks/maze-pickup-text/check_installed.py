"""Check both installed notebooks on the normal March practice command."""
from collections import defaultdict
import gzip
import json
from hashlib import sha256
from check import HERE, load, packed, picture, replay_window
from terrain import MazeTerrain


def summarize(path, full, day='2026-03-11', identity=None, reader=MazeTerrain):
    run=packed(path)
    r,turns=run['receipt'],run['turns']
    idn=identity or load(HERE/'identity.json')
    assert (r['notebook_sha256'],r['source_sha256'])==(idn['candidate'],idn['candidate_agent'])
    assert r['practice_date']==day and r['game']=='blarglike'
    assert run['parquet']==[r['gateway_row']] and r['gateway_row']['score']==0
    assert not any(r[k] for k in ('refused','dropped','agent_errors'))
    assert (r['wall_capped_s']==r['game_s']<60*r['minutes'] if r['wall_capped_s'] else r['game_s']==60*r['minutes'])
    frames=[t['frame'] for t in turns]
    wanted=set(range(4,int(r['game_s']*20),4))
    assert sorted(set(frames))==frames and set(frames)<=wanted and len(frames)==r['steps']
    for a,b in zip(turns,turns[1:]):
        if a['frame']+4==b['frame']:
            ack=b['previous'];assert ack['ok'] is True and ack['tool']==a['tool'] and ack['frame']==b['frame']
            assert not any(ack.get(k) for k in ('error','notice','dropped','replaced'))
    shared=0
    verified=[]
    known={t['frame']:t for t in full}
    own={t['frame']:t for t in turns}
    recorded=defaultdict(dict)
    saved=set()
    exits=[]
    for row in turns:
        prior=known.get(row['frame'])
        if prior and prior['image_sha256']==row['image_sha256']:
            shared+=1
        for c in row['terrain_corrections'] or []:
            assert row['maze_tiles'][c['index']]=='.'
            verified.append([row['frame'],c['index']])
        for p in row['terrain_pictures'] or []:
            assert own[p['frame']]['image_sha256']==p['sha256']
            saved.add(p['sha256'])
            recorded[p['reference_frame'],p['index']][p['frame']]=p
    assert len(saved)==run['retained_pictures']
    sizes={t['image_sha256']:t['image_bytes'] for t in turns}
    assert all(type(n) is int and n>0 for n in sizes.values())
    if run['selected'] is not None:
        assert run['selected']==idn['candidate'] and verified and r['wall_capped_s'] is None
        verified_again=[]
        for (ref,index),event in recorded.items():
            sources=[]
            covered=[]
            for f,p in sorted(event.items()):
                t=own[f]
                raw,hud,_=picture(p['sha256'])
                assert hud==t['hud']
                corrected=list(raw)
                for c in t['terrain_corrections'] or []:
                    assert corrected[c['index']]==c['raw']
                    corrected[c['index']]=c['value']
                assert ''.join(corrected)==t['maze_tiles']
                sources.append(dict(t,raw=raw,corrections=t['terrain_corrections'] or []))
                if p['role']=='covered':
                    covered.append(f)
                    verified_again.append([f,index])
            if any(p['role']=='floor_again' for p in event.values()):
                replay_window(sources,index,covered,reader=reader)
            else:
                assert day=='2026-03-12'
                from check_exit import verify_exit
                exits.append(verify_exit(run,ref,index,covered))
        assert sorted(verified_again)==sorted(verified)
    clocks=run['timings']
    assert [r['frame'] for r in clocks]==frames and all(r['ok'] for r in clocks)
    gaps=[dict(preceding=a['frame'],next=b['frame'],round_trip_ms=a['relay_ms'],
               agent_wall_ms=round(a['agent_wall_ns']/1e6,3),
               agent_thread_cpu_ms=round(a['agent_thread_cpu_ns']/1e6,3))
          for a,b in zip(clocks,clocks[1:]) if b['frame']-a['frame']>4]
    return dict(decisions=len(frames),missing=sorted(wanted-set(frames)),peak=r['displayed_peak']['score'],
                game_s=r['game_s'],requested_s=60*r['minutes'],wall_capped_s=r['wall_capped_s'],
                retained_pictures=len(saved),retained_jpeg_bytes=sum(sizes[k] for k in saved),
                unique_delivered_jpeg_bytes=sum(sizes.values()),matched_mac_pictures=shared,verified_corrections=verified,
                separate_exit_checks=exits,timings_before_gaps=gaps,selected=run['selected'])


def check():
    full=packed(HERE/'march-trial.json.gz')['turns']
    result={}
    suites=load(HERE/'suites.json')
    files=load(HERE/'linux-identity.json')['files']
    for name in ('maze_terrain_witness.py','maze_motion.py'):
        assert sha256((HERE/'reproduce'/name).read_bytes()).hexdigest()==files[name]
    linux=(HERE/'reproduce/maze_terrain_witness.py').read_text()
    assert (HERE/'terrain.py').read_text().split('class MazeTerrain:',1)[1].rstrip() in linux
    for host in ('mac','linux'):
        result[host]=summarize(HERE/(host+'-installed.json.gz'),full)
        receipt=load(HERE/(host+'-selection.json'))
        assert receipt['notebook']==result[host]['selected'] and receipt['tests']==suites[host]['count']
        assert receipt['files']['practice_notebook.py']==suites[host]['runner']
    result['linux_prior_to_selection']=summarize(HERE/'linux-trial.json.gz',full)
    earlier=HERE.parent/'fresh-maze/2026-03-12/selected/turns.jsonl.gz'
    historic=[json.loads(line) for line in gzip.decompress(earlier.read_bytes()).splitlines()]
    other=summarize(HERE/'mac-march12-installed.json.gz',historic,day='2026-03-12')
    other['matched_archived_pictures']=other.pop('matched_mac_pictures')
    result['mac_march12']=other
    result['mac_four_games']=four_games(HERE/'mac-circuit.json.gz',load(HERE/'identity.json'),30)
    return result


def four_games(path,ident,seconds):
    circuit=packed(path)
    assert circuit['notebook']==ident['candidate'] and circuit['agent']==ident['candidate_agent']
    assert set(circuit['games'])=={'blarglike','off_line','cavebots','asteroid_capitalist'}
    assert len(circuit['parquet'])==4 and {r['game_id'] for r in circuit['parquet']}==set(circuit['games'])
    result={}
    schedule=set(range(4,seconds*20,4))
    for game,record in circuit['games'].items():
        receipt=record['receipt'];turns=record['turns']
        assert receipt['game_s']==seconds and receipt['steps']==len(turns) and receipt['gateway_row'] in circuit['parquet']
        assert not any(receipt[k] for k in ('wall_capped_s','agent_errors','refused','dropped'))
        events=[r['frame'] for r in turns]
        assert events==sorted(set(events)) and set(events)<=schedule
        assert record['missing']==sorted(schedule-set(events))
        result[game]=dict(decisions=len(turns),missing=record['missing'])
    return result


if __name__=='__main__':
    print(json.dumps(check(),indent=2))
