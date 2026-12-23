"""Reconcile each second steering substitution against its original one-change race."""
import argparse
from pathlib import Path
import sys
from cross import CASES, HERE, UP, choice, first, read, save
from score import cards, inspect_race, keys_at, parsed, sheet, steering


def races(root):
    for case in CASES:
        yield 'cross',case,root/'cross'/case
    if (HERE/'repeats.json').is_file():
        for case in read(HERE/'repeats.json'):
            yield 'cross-repeat',case,root/'cross-repeat'/case


def measure(root, previous, source, kit):
    sys.path[:0] = [str(source),str(kit)]
    import agent
    from race_score import read_race_score
    choices=read(HERE/'choices.json')
    assert choices == {n:choice(n) for n in CASES}
    old_ids=read(first.HERE/'builds.json')
    builds=read(HERE/'builds.json')
    labels=read(HERE/'labels.json')
    old_results=read(first.HERE/'results.json')['cases']
    used=set()
    cases={}
    for group,name,folder in races(root):
        base=previous/name
        original=base/'holdout4-player'
        race=folder/'holdout4-player'
        old=inspect_race(base,'player',old_ids[name],labels,agent,read_race_score)
        assert all(old[k]==old_results['first-'+name][k] for k in old)
        assert old['complete'] and old_results['first-'+name]['eligible']
        host=read(folder/'host.json')
        assert (host['case'],host['os'],host['machine'])==(name,'Linux','x86_64')
        assert host['stage']['notebook']==old_ids['control']['notebook'] and host['stage']['verified_files']==102
        assert read(folder/'builds.json')=={'player':builds[name]}
        candidate=inspect_race(folder,'player',builds[name],labels,agent,read_race_score)
        assert candidate['layout']==old['layout']
        for f in (race,original):
            used.update(c['score_crop'] for c,_ in cards(f))
        path=steering(original,race)
        t=choices[name];frame=t['frame']
        turn=next((r for r in parsed(race,'turns.jsonl') if r['frame']==frame),{})
        actual=keys_at(race,frame)
        assert keys_at(original,frame)==t['original']
        assert t['original'][0]==t['replacement'][0] and t['original'][1]!=t['replacement'][1]
        eligible = (candidate['complete'] and turn.get('image_sha256')==t['image']
            and [turn.get('tool'),turn.get('params')]==['sequence',{'steps':agent.race_key_steps(t['replacement'])}]
            and actual==t['replacement'] and path['first_different_request']==frame
            and path['matched_prior_requests']==frame//4-1 and path['matched_prior_pictures']>=frame+5)
        row=dict(original=old, changed=candidate, first_possible_picture=frame+6, comparison=path,
                 frame=frame, accepted=actual, eligible=eligible)
        if eligible:
            life=int(name[4])-1
            assert old['crash_frames'][:life]==candidate['crash_frames'][:life]
            assert old['cards'][:life]==candidate['cards'][:life]
            ends=[(r['crash_frames']+[2400])[life] for r in (old,candidate)]
            scores=[(r['cards']+[r['final']])[life] for r in (old,candidate)]
            row.update(life=life+1,ends=ends,points=scores,
                       improved=ends[1]>ends[0] and scores[1]>scores[0],
                       worsened=ends[1]<ends[0] and scores[1]<scores[0])
        cases[group+'/'+name] = row
    assert used==set(labels)
    return cases


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ('root','previous','source','kit'):
        cli.add_argument(name,type=Path)
    cli.add_argument('--cards',action='store_true')
    cli.add_argument('--check',action='store_true')
    a=cli.parse_args()
    if a.cards:
        entries=[('original',n,a.previous/n/'holdout4-player') for n in CASES]
        entries += [(g,n,p/'holdout4-player') for g,n,p in races(a.root)]
        sheet(a.root,HERE/'cards.png',races=entries)
    else:
        result=measure(a.root,a.previous,a.source,a.kit)
        if a.check:
            assert result==read(HERE/'results.json')
        else:
            save(HERE/'results.json',result)
        print([(n,r['eligible'],r.get('ends'),r.get('points')) for n,r in result.items()])
