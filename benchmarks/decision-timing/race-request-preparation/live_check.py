"""Check the ordinary CLI receipts, input-to-wire equivalence and measured preparation cost."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import tarfile


def compare_maze_opening(folder,current,notebook):
    previous_path=folder.parents[1]/'cave-counter-reuse/linux/circuit.json.gz'
    previous=json.loads(gzip.decompress(previous_path.read_bytes()))
    earlier=next(e for e in previous['episodes'] if e['practice']['game']=='blarglike')
    assert earlier['practice']['notebook_sha256']==notebook
    old={r['frame']:r for r in earlier['turns']}
    timers={r['frame']:r for r in earlier['decisions']}
    new={r['frame']:r for r in current['turns']}
    frames=list(range(4,21,4))
    with tarfile.open(folder/'maze-opening.tar.gz') as archive:
        assert archive.getnames()==[str(f)+'.jpg' for f in frames]
        for f in frames:
            member=archive.getmember(str(f)+'.jpg')
            assert member.isfile() and sha256(archive.extractfile(member).read()).hexdigest()==new[f]['sha256']==old[f]['image_sha256']
            assert new[f]['action']==[old[f]['tool'],old[f]['params']]
    assert 24 in old and 24 not in new
    return dict(matched_picture_and_action_frames=frames,
                earlier_cpu_ns=timers[20]['agent_thread_cpu_ns'],current_cpu_ns=new[20]['cpu_ns'],
                earlier_wall_ns=timers[20]['agent_wall_ns'],current_wall_ns=new[20]['wall_ns'])


def installed_circuit(folder,host,runs):
    installation=json.loads((folder/(host+'-install.json')).read_text())
    tested=runs['reuse']
    assert installation['runner']==tested['cli'] and installation['selected_notebook']==tested['notebook']
    assert installation['builder']==sha256((folder/'builder.py').read_bytes()).hexdigest()
    assert installation['runner']!=installation['previous_runner']
    tests=json.loads((folder/(host+'-tests.json')).read_text())
    assert len(tests)==2 and all(t['ok'] and t['returncode']==0 for t in tests)
    archive=folder/(host+'-circuit.json.gz')
    data=json.loads(gzip.decompress(archive.read_bytes()))
    assert data['notebook']==tested['notebook'] and len(data['parquet'])==4
    assert set(data['games'])=={'off_line','blarglike','cavebots','asteroid_capitalist'}
    games={}
    for game,episode in data['games'].items():
        r=episode['receipt']
        assert r['game']==game and r['game_s']==30 and r['practice_request_builder']=='reuse-tool-catalog'
        assert r['gateway_row'] in data['parquet']
        assert not any(r[k] for k in ('agent_errors','refused','dropped','wall_capped_s'))
        frames=[t['frame'] for t in episode['turns']]
        schedule=set(range(4,600,4))
        assert len(frames)==r['steps'] and frames==sorted(set(frames)) and set(frames)<=schedule
        assert episode['missing']==sorted(schedule-set(frames))
        assert all(len(t['sha256'])==64 and t['cpu_ns']>0 and t['wall_ns']>0 for t in episode['turns'])
        around_gaps=[]
        for prior,following in zip(episode['turns'],episode['turns'][1:]):
            if following['frame']>prior['frame']+4:
                around_gaps.append(dict(previous=prior['frame'],next=following['frame'],
                                        relay_ms=prior['relay_ms'],agent_wall_ms=prior['wall_ns']/1e6,
                                        next_receipt=following['previous']))
        games[game]={'delivered':len(frames),'missing':episode['missing'],'around_gaps':around_gaps}
        if host=='linux' and game=='blarglike':
            games[game]['same_opening']=compare_maze_opening(folder,episode,data['notebook'])
    return games


def check_live_cases(folder):
    hosts={}
    modes=('stock','reuse')
    for host in ('mac','linux'):
        runs={}
        observations={}
        for mode in modes:
            p=folder/f'{host}-{mode}.json.gz'
            run=json.loads(gzip.decompress(p.read_bytes()))
            r=run['receipt']
            rows=run['rows']
            assert mode==run['mode'] and run['builder']==sha256((folder/'builder.py').read_bytes()).hexdigest()
            assert r['game']=='off_line' and r['game_s']==30 and r['steps']==len(rows)
            assert not any(r[k] for k in ('agent_errors','dropped','refused','wall_capped_s'))
            assert r.get('practice_request_builder')==('reuse-tool-catalog' if mode=='reuse' else None)
            frames=[t['frame'] for t in rows]
            schedule=set(range(4,600,4))
            assert frames==sorted(set(frames)) and set(frames)<=schedule
            for t in rows:
                assert t['sent']==t['reference'] and len(t['sent'])==64 and len(t['image'])==64
                assert t['cpu_ns']>0 and 0<t['wall_ns']<=(t['relay_ms']+.001)*1e6
            for a,b in zip(rows,rows[1:]):
                ack=b['previous']
                assert ack['tool']==a['action'][0] and ack['ok'] and not ack['error'] and ack['frame']==b['frame']
            cpu=[t['cpu_ns'] for t in rows]
            exchange=sorted(t['relay_ms'] for t in rows)
            score=(r.get('practice_score') or {}).get('value')
            if score is None:score=(r.get('racing') or {}).get('best_visible')
            if host=='mac':
                picture=r['practice_score']['picture']
                assert picture['sha256']==sha256((folder/'race-169.jpg').read_bytes()).hexdigest()
                assert picture['score']==score and (picture['frame'],picture['sha256']) in {
                    (t['frame'],t['image']) for t in rows}
            runs[mode]=dict(delivered=len(rows),missing=sorted(schedule-set(frames)),median_ns=median(cpu),
                            total_ns=sum(cpu),mean_ns=sum(cpu)/len(rows),first_cpu_ns=cpu[0],
                            exchange_median_ms=median(exchange),exchange_p95_ms=exchange[(95*len(exchange)-1)//100],
                            exchange_max_ms=exchange[-1],
                            peak_score=score,notebook=r['notebook_sha256'],seed=r['seed'],cli=run['cli'])
            observations[mode]={r['frame']:r for r in rows}
        base,candidate=(runs[mode] for mode in modes)
        assert all(base[k]==candidate[k] for k in ('notebook','seed','cli'))
        a,b=(observations[mode] for mode in modes)
        common=a.keys()&b.keys()
        same_image=sum(a[f]['image']==b[f]['image'] for f in common)
        same_actions=sum(a[f]['action']==b[f]['action'] for f in common)
        same_input_different_action=sum(a[f]['image']==b[f]['image'] and a[f]['action']!=b[f]['action'] for f in common)
        faster=all(candidate[k]<=.8*base[k] for k in ('median_ns','mean_ns'))
        hosts[host]=dict(runs=runs,common=len(common),same_picture=same_image,same_action=same_actions,
                         same_picture_different_action=same_input_different_action,material=faster,
                         installed_circuit=installed_circuit(folder,host,runs))
    assert hosts['mac']['runs']['stock']['notebook']==hosts['linux']['runs']['stock']['notebook']
    return hosts
