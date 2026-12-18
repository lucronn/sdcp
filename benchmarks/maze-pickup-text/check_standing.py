"""Qualify the continued, per-turn pixel check while the same pickup message remains visible."""
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
import sys
from check import HERE, archived, examine, load, packed, picture, pickup_receipts, replay_window
from check_installed import four_games,summarize

SUB=HERE/'standing-text'
spec=spec_from_file_location('continued_terrain',SUB/'terrain.py')
module=module_from_spec(spec)
spec.loader.exec_module(module)
Reader=module.MazeTerrain


def observed(row):
    raw=list(row['maze_tiles'])
    for c in row['terrain_corrections'] or []:
        raw[c['index']]=c['raw']
    return ''.join(raw)


def persistent_window():
    before=packed(HERE/'exit-oracle.json.gz')
    after=packed(SUB/'oracle.json.gz')
    idn=load(SUB/'identity.json')
    assert before['receipt']['notebook_sha256']==idn['selected']
    assert after['receipt']['notebook_sha256']==idn['candidate'] and after['receipt']['source_sha256']==idn['candidate_agent']
    for r in (before['receipt'],after['receipt']):
        assert r['practice_date']=='2026-03-12' and r['game_s']==90 and r['wall_capped_s'] is None
        assert not any(r[k] for k in ('refused','dropped','agent_errors'))
    old={r['frame']:r for r in before['turns']}
    new={r['frame']:r for r in after['turns']}
    prior=load(HERE/'exit-actions.json')['overrides']
    participant=[json.loads(s) for s in (SUB/'participant.jsonl').read_bytes().splitlines()]
    assert [t['frame'] for t in participant]==[t['frame'] for t in prior]
    start=participant[0]['frame']
    c,=new[start]['terrain_corrections']
    i,ref=c['index'],c['reference_frame']
    cadence=new[start]['grid_frames']
    for orig,now in zip(prior,participant,strict=True):
        f=now['frame']
        assert now['sent']==orig['sent']==[new[f]['tool'],new[f]['params']]
        assert old[f]['image_sha256']==new[f]['image_sha256']==now['image_sha256']
        assert now['participant_changes']==(new[f]['terrain_corrections'] or [])
    window=[];covered=[];extra=[]
    for f in range(ref-3*cadence,participant[-1]['frame']+cadence,cadence):
        row=new[f]
        raw,hud,_=picture(row['image_sha256'])
        assert row['image_sha256']==old[f]['image_sha256']
        assert raw==observed(row)==observed(old[f]) and hud==row['hud']==old[f]['hud']
        changes=row['terrain_corrections'] or []
        window.append(dict(row,corrections=changes,raw=raw))
        if f>=start and raw[i]=='#':
            assert row['maze_tiles'][i]=='.' and any(c['index']==i and c['reference_frame']==ref for c in changes)
            covered.append(f)
            if old[f]['maze_tiles'][i]=='#':
                assert f-ref>8*cadence
                extra.append(f)
        elif f>start and raw[i]=='.':
            break
    verified=replay_window(window,i,covered,reader=Reader)
    assert extra and verified['identical_before'] is not None and verified['restored']>extra[-1]
    return dict(tile=i,first=start,first_raw_again=extra[0],last_covered=covered[-1],newly_corrected=extra,
                continued_frames=covered,restored=verified['restored'],identical_before=verified['identical_before'])


def validate():
    idn=load(SUB/'identity.json')
    old=load(HERE/'identity.json')
    assert idn['selected']==old['candidate'] and idn['selected_agent']==old['candidate_agent']
    base=(HERE/'terrain.py').read_text()
    limit="                        if frame - reference > 8 * cadence:\n                            continue\n"
    assert base.count(limit)==1 and base.replace(limit,'').rstrip()==(SUB/'terrain.py').read_text().rstrip()
    assert all(('-'+line) in (SUB/'persistent.patch').read_text() for line in limit.splitlines())
    issues=persistent_window()
    native=load(SUB/'native-persistent.json')
    assert native['observer']==load(SUB/'linux-identity.json')['files']['maze_terrain_witness.py']
    previous_linux=(HERE/'reproduce/maze_terrain_witness.py').read_text()
    assert previous_linux.count(limit)==1 and sha256(previous_linux.replace(limit,'').encode()).hexdigest()==native['observer']
    oracle={r['frame']:r for r in packed(SUB/'oracle.json.gz')['turns']}
    frames=[r['frame'] for r in native['observations']]
    assert frames==list(range(issues['identical_before']-12,issues['restored']+1,4))
    baseline={r['frame']:r for r in packed(HERE/'exit-oracle.json.gz')['turns']}
    assert load(SUB/'replay-frames.json')==[{k:baseline[f][k] for k in ('frame','grid_frames','previous','image_sha256','hud')} for f in frames]
    for sample in native['observations']:
        expected=oracle[sample['frame']]
        assert (sample['image'],sample['tile'],sample['changes'])==(expected['image_sha256'],
            expected['maze_tiles'][issues['tile']],expected['terrain_corrections'] or [])
    result={}
    for day in ('march','june'):
        baseline=packed(HERE/(day+'-trial.json.gz'));candidate=packed(SUB/(day+'.json.gz'))
        assert (baseline['receipt']['seed'],baseline['receipt']['opening_layout'])==(
            candidate['receipt']['seed'],candidate['receipt']['opening_layout'])
        a,b=baseline['turns'],candidate['turns']
        controls=examine(day+'-trial',True,old)
        trial=examine(day,True,idn,folder=SUB,reader=Reader)
        common={r['frame']:r for r in a}
        pairs=[(common[r['frame']],r) for r in b if r['frame'] in common]
        result[day]=dict(selected=controls,trial=trial,matched_frames=len(pairs),
                         same_images=sum(x['image_sha256']==y['image_sha256'] for x,y in pairs),
                         same_actions=sum((x['tool'],x['params'])==(y['tool'],y['params']) for x,y in pairs))
    return dict(standing=issues,linux_replay_frames=frames,archived=archived(Reader),archived_pickups=pickup_receipts(Reader),games=result,
                qualified=bool(issues['newly_corrected']) and result['march']['trial']['agent_corrections']>0 and
                          all(v['trial']['peak']>=v['selected']['peak'] for v in result.values()))


def installed():
    idn=load(SUB/'identity.json')
    output={}
    suites=load(SUB/'suites.json')
    for host in ('mac','linux'):
        rec=load(SUB/(host+'-selection.json'))
        assert rec['notebook']==idn['candidate'] and rec['source']==idn['candidate_agent']
        assert rec['tests']==suites[host]['count'] and rec['files']['practice_notebook.py']==suites[host]['runner']
        assert rec['files']['maze_terrain_evidence.py']==idn['evidence']
        if host=='mac':
            assert rec['files']['agent.py']==idn['candidate_agent']
        else:
            assert rec['files']==load(SUB/'linux-identity.json')['files']
        output[host]=summarize(SUB/(host+'-installed.json.gz'),packed(SUB/'march.json.gz')['turns'],identity=idn,reader=Reader)
    output['mac_four_games']=four_games(SUB/'mac-circuit.json.gz',idn,15)
    return output


if __name__=='__main__':
    print(json.dumps(installed() if sys.argv[1:]==['--installed'] else validate(),indent=2))
