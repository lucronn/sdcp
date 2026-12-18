"""Collect and independently check the two ten-minute organizer runs."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
import shutil
import tarfile


def collect_game(source,folder):
    from collect import collect
    captured=collect(source)
    sample,=captured['episodes']
    receipt=json.loads((source/'practice.json').read_text())
    for k in ('cave_digs','cave_builds','cave_survival','seed'):
        sample['practice'][k]=receipt[k]
    (folder/'evidence').mkdir(parents=True,exist_ok=True)
    photos=receipt['cave_survival']['best_battle_hud_interval']['images'].values()
    for photo in photos:
        shutil.copyfile(source/photo['image'],folder/'evidence'/photo['image'])
    sample['last_evidence']={}
    for key in ('dig_outcome','cave_build_spend'):
        events=[r[key] for r in sample['turns'] if key in r and r[key].get('image') and
                (key!='dig_outcome' or r[key]['outcome']=='excavated')]
        if events:
            name=events[-1]['image']
            shutil.copyfile(source/name,folder/'evidence'/name)
            sample['last_evidence'][key]=dict(file=name,sha256=sha256((source/name).read_bytes()).hexdigest())
    (folder/'run.json.gz').write_bytes(gzip.compress(json.dumps(captured,separators=(',',':')).encode(),mtime=0))


def full_games(root, frozen):
    from review_events import review
    game={}
    traces={}
    index=json.loads((root/'ten-minutes/event-pictures.json').read_text())
    with tarfile.open(root/'ten-minutes/event-pictures.tar.xz') as pictures:
        keys={m.name for m in pictures if sha256(pictures.extractfile(m).read()).hexdigest()==m.name}
    assert keys==set(index['base'].values())|set(index['trial'].values())
    for arm in ('base','trial'):
        folder=root/'ten-minutes'/arm
        captured=json.loads(gzip.decompress((folder/'run.json.gz').read_bytes()))
        sample,=captured['episodes']
        r=sample['practice']; rows=sample['turns'];traces[arm]={x['frame']:x for x in rows}
        by_frame=traces[arm]
        assert len(rows)==len(by_frame)==r['steps']==len(sample['decisions'])==len(captured['server'])
        assert r['game']=='cavebots' and r['game_s']==600 and r['wall_capped_s'] is None
        assert r['notebook_sha256']==frozen[arm]['notebook'] and r['source_sha256']==frozen[arm]['source']
        assert r['dropped']==r['agent_errors']==r['refused']==0
        for row,call,event in zip(rows,sample['decisions'],captured['server'],strict=True):
            assert call==dict(event,relay_ms=row['relay_ms']) and call['ok'] is True and 0<=call['agent_wall_ns']<=round(1e6*call['relay_ms'])+500
            assert (row['frame'],row['seconds'])==(call['frame'],call['seconds'])
        assert sample['cadence']['replies']==len(rows)==r['decision_timing']['paired_calls']
        frames=list(by_frame); assert frames==sorted(frames) and set(frames)<=set(range(4,12000,4))
        digs=[x['dig_outcome'] for x in rows if x.get('dig_outcome',{}).get('outcome')=='excavated']
        names={}
        for row in rows:
            for kind in ('dig_outcome','cave_build_offer','cave_build_spend'):
                event=row.get(kind) or {}
                if event.get('image'):
                    name=event['image']
                    names[name]=index[arm][name]
                    if kind!='dig_outcome':assert names[name]==row['image_sha256']
        assert names==index[arm]
        for dig in digs:
            first,changed,confirmed=dig['pictures']
            assert first['frame']==dig['click_frame']<dig['applied_frame']<=changed['frame']<confirmed['frame']
            assert min(changed['stone'],confirmed['stone'])>first['stone'] and confirmed['frame']==changed['frame']+4
            assert all(by_frame[p['frame']]['image_sha256']==p['sha256'] for p in dig['pictures'])
        assert len(digs)==r['cave_digs']['excavated']
        builds=[x['cave_build_spend'] for x in rows if 'cave_build_spend' in x]
        assert builds==r['cave_builds']['verified']
        for build in builds:
            assert build['stone']-build['stone_after']==build['cost'] and build['frame']<build['observed_frame']
        battle=r['cave_survival']['best_battle_hud_interval']
        for side in ('start','end'):
            evidence=battle['images'][side]
            orig=(folder/'evidence'/evidence['image']).read_bytes()
            assert sha256(orig).hexdigest()==evidence['sha256']==by_frame[battle[side+'_frame']]['image_sha256']
        interval=range(battle['start_frame'],battle['end_frame']+1,4)
        assert all(by_frame[f]['cave_scene']=='battle' for f in interval)
        assert battle['duration_s']==(interval[-1]-interval[0])/20
        for evidence in sample['last_evidence'].values():
            assert sha256((folder/'evidence'/evidence['file']).read_bytes()).hexdigest()==evidence['sha256']
        audit=review(root,rows)
        assert len(digs)==audit['recorder_digs'] and len(builds)==audit['recorder_buildings']
        game[arm]=dict(frames=len(rows),missing_grid=sorted(set(range(4,12000,4))-set(frames)),
                       digs=audit['verified_digs'],buildings=audit['verified_buildings'],readback=audit,pictured_battle_s=battle['duration_s'],
                       last_dig_frame=digs[-1]['pictures'][-1]['frame'] if digs else None)
    a,b=traces['base'],traces['trial'];common=sorted(a.keys() & b.keys())
    game['comparison']=dict(common_frames=len(common),
                            identical_pictures=sum(a[f]['image_sha256']==b[f]['image_sha256'] for f in common),
                            identical_moves=sum((a[f]['tool'],a[f]['params'])==(b[f]['tool'],b[f]['params']) for f in common))
    return game


if __name__=='__main__':
    root=Path(__file__).resolve().parent
    print(json.dumps(full_games(root,json.loads((root/'frozen.json').read_text())),indent=2))
