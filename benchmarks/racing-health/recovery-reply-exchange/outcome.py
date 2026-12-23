"""Compare the accepted programs, complete camera histories and pictured life scores."""
import argparse
from pathlib import Path
import sys
from exchange import CASES, HERE, HEALTH, PARENTS, ROADS, ROLES, read, save
from choices import choices
sys.path.insert(0,str(HEALTH/'right-turn-clearance'))
from score import cards, inspect_race, keys_at, parsed, sheet, steering


def attempts(root):
    for case in CASES:
        yield 'first', case, root/'first'/case
    if (HERE/'repeats.json').exists():
        for case in read(HERE/'repeats.json'):
            yield 'repeat', case, root/'repeat'/case


def same(path):
    return path['differing_requests'] == path['differing_pictures'] == 0


def outcome(root, originals, parents):
    sys.path[:0] = [str(parents/'release'), str(parents/'kit')]
    import agent
    from race_score import read_race_score
    bounds = read(HERE/'choices.json')
    assert choices(originals) == bounds
    labels = read(HERE/'labels.json')
    used = set()
    identities = read(HERE/'builds.json')
    parent_ids = read(PARENTS/'builds.json')
    originals_by_road = {}
    attempts_by_case = {}
    def score(folder, role, identity, name, seed):
        race = folder/(name+'-'+role)
        used.update(card['score_crop'] for card,_ in cards(race))
        return inspect_race(folder,role,identity,labels,agent,read_race_score,road=name,seed=seed)
    for road,(group,seed) in ROADS.items():
        folder = originals/group/road
        rows = {}
        prior = read(PARENTS/(group+'.json'))['roads'][road]
        for role in ROLES:
            actual = score(folder,role,parent_ids[role],road,seed)
            assert all(actual[key]==prior[role][key] for key in ('best','crash_frames','cards','layout','controls','complete','final'))
            rows[role] = actual
        originals_by_road[road] = rows
    for group,case,folder in attempts(root):
        road,mode = case.split('-')
        source_group,seed = ROADS[road]
        host = read(folder/'host.json')
        ids = identities[case]
        assert read(folder/'builds.json') == ids
        assert host['os']=='Linux' and host['machine']=='x86_64'
        assert host['stage']['verified_files']==102 and host['stage']['notebook']==parent_ids['release']['notebook']
        assert set(host['order'])==set(ROLES) and host['order'][0]==CASES[case][2]
        target = bounds[road]
        tick = target['frame']
        rows = {}
        for role in ROLES:
            other = 'release' if role=='trial' else 'trial'
            data = score(folder,role,ids[role],case,seed)
            assert data['layout']==target['layout']
            race = folder/(case+'-'+role)
            base = originals/source_group/road
            to_parents = {r: steering(base/(road+'-'+r),race) for r in ROLES}
            receipt = next((r for r in parsed(race,'turns.jsonl') if r['frame']==tick), {})
            keys = keys_at(race,tick)
            expected = target[other if mode=='exchange' else role]
            got = [receipt.get('tool'),receipt.get('params')]
            applied = got==expected['action'] and receipt.get('image_sha256')==target['picture'] and keys==expected['keys']
            path = to_parents[role]
            prefix = (same(path) if mode=='control' else
                      path['first_different_request']==tick and path['matched_prior_requests']==tick//4-1
                      and path['matched_prior_pictures']>=target['first_possible_picture']-1)
            eligible = data['complete'] and applied and prefix
            row = dict(race=data,comparison=to_parents,action=got,keys=keys,eligible=eligible)
            if eligible:
                original = originals_by_road[road][role]
                life = sum(f<tick for f in original['crash_frames'])
                assert data['crash_frames'][:life] == original['crash_frames'][:life]
                assert data['cards'][:life] == original['cards'][:life]
                def life_at(r):
                    return dict(end=(r['crash_frames']+[2400])[life],points=(r['cards']+[r['final']])[life])
                row.update(life=life+1,parent_life=life_at(original),changed_life=life_at(data))
            rows[role] = row
        attempts_by_case[group+'/'+case] = rows
    assert used==set(labels)
    repeats = read(HERE/'repeats.json') if (HERE/'repeats.json').exists() else []
    incomplete = [case for case in CASES if any(not row['race']['complete'] for row in attempts_by_case['first/'+case].values())]
    assert set(repeats)==set(incomplete)
    conclusions = {}
    for road in ROADS:
        def retained(mode):
            case = road+'-'+mode
            return attempts_by_case[('repeat/' if case in repeats else 'first/')+case]
        controls, swapped = retained('control'), retained('exchange')
        eligible = all(r['eligible'] for rows in (controls,swapped) for r in rows.values())
        exchange = eligible and all(same(swapped[r]['comparison']['release' if r=='trial' else 'trial']) for r in ROLES)
        conclusions[road] = dict(eligible=eligible,exact_exchange=exchange,
            original={r:controls[r]['race']['best'] for r in ROLES},swapped={r:swapped[r]['race']['best'] for r in ROLES})
    return dict(originals=originals_by_road, attempts=attempts_by_case, conclusions=conclusions)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for arg in ('root','originals','players'):
        cli.add_argument(arg,type=Path)
    cli.add_argument('--check',action='store_true')
    cli.add_argument('--cards',action='store_true')
    args=cli.parse_args()
    if args.cards:
        races=[('original',road+'-'+role,args.originals/group/road/(road+'-'+role))
               for road,(group,_) in ROADS.items() for role in ROLES]
        races.extend((g,case+'-'+role,path/(case+'-'+role)) for g,case,path in attempts(args.root) for role in ROLES)
        sheet(args.root,HERE/'cards.png',races=races)
    else:
        result=outcome(args.root.resolve(),args.originals.resolve(),args.players.resolve())
        if args.check: assert result==read(HERE/'results.json')
        else: save(HERE/'results.json',result)
        print(result['conclusions'])
