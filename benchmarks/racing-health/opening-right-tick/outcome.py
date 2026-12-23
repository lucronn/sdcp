"""Measure the first life and all later lives from the native cameras and accepted inputs."""
import argparse
from pathlib import Path
import sys

from race import HERE, HEALTH, ROAD, read, save
from register import register
sys.path.insert(0, str(HEALTH/'right-turn-clearance'))
from score import cards, inspect_race, keys_at, parsed, sheet, steering


def scheduled(race):
    """Expand the four applicable key states from each received participant packet."""
    result = {}
    for p in parsed(race, 'packets.jsonl'):
        for tick in range(p['frame'], p['frame']+4):
            active = [item['keys'] for item in p['program']
                      if item['start_frame'] <= tick < item['end_frame']]
            assert len(active) <= 1
            result[tick] = active[0] if active else []
    return result


def attempts(root):
    cases = read(HERE/'builds.json')
    repeats = read(HERE/'repeats.json') if (HERE/'repeats.json').exists() else []
    for group, names in [('first', cases), ('repeat', repeats)]:
        for name in names:
            yield group, name, root/group/name


def outcome(root, original, source, kit):
    sys.path[:0] = [str(source), str(kit)]
    import agent
    from race_score import read_race_score
    target = register(original)
    assert target == read(HERE/'choice.json')
    ids = read(HERE/'builds.json')
    labels = read(HERE/'labels.json')
    used = set()
    def measure(folder, role, identity):
        race = folder/(ROAD+'-'+role)
        used.update(row['score_crop'] for row, _ in cards(race))
        row = inspect_race(folder, role, identity, labels, agent, read_race_score, road=ROAD, seed=669952)
        row['first_life'] = (row['cards']+[row['final']])[0]
        row['first_end'] = (row['crash_frames']+[2400])[0]
        return row
    original_row = measure(original.parent, 'trial', ids['control'])
    prior = read(HEALTH/'next-program-clearance/unseen.json')['roads'][ROAD]['trial']
    assert all(original_row[k]==prior[k] for k in ('best','cards','final','layout','controls','crash_frames','complete'))
    assert original_row['complete'] and original_row['first_life']==30 and original_row['first_end']==116
    base_keys = scheduled(original)
    frame = target['frame']
    effect = target['first_possible_picture']
    rows = {}
    retained = {}
    for group, case, folder in attempts(root):
        host = read(folder/'host.json')
        assert (host['case'],host['os'],host['machine'])==(case,'Linux','x86_64')
        assert host['stage']['verified_files']==102 and host['stage']['notebook']==ids['control']['notebook']
        assert read(folder/'builds.json') == {'player':ids[case]}
        row = measure(folder,'player',ids[case])
        race = folder/(ROAD+'-player')
        path = steering(original,race)
        got = keys_at(race, frame)
        observed = next((r for r in parsed(race,'turns.jsonl') if r['frame']==frame),{})
        wanted = target['original'] if case=='control' else target['alternatives'][case]
        expected_action = ['sequence',{'steps':agent.race_key_steps(wanted)}]
        applied = (got==wanted and observed.get('image_sha256')==target['image']
                   and [observed.get('tool'),observed.get('params')]==expected_action)
        actual_keys = scheduled(race)
        changed_keys = [t for t in sorted(actual_keys.keys() | base_keys.keys())
                        if actual_keys.get(t)!=base_keys.get(t)]
        if case=='control':
            matched = path['differing_requests']==path['differing_pictures']==0 and not changed_keys
        else:
            matched = (path['first_different_request']==frame and path['matched_prior_requests']==frame//4-1
                       and path['matched_prior_pictures']>=effect-1 and changed_keys[:1]==[effect-1])
        row.update(steering=path, accepted=got, first_changed_key=next(iter(changed_keys),None),
                   same_opening_fingerprint=row['layout']==target['layout'],
                   eligible=row['complete'] and applied and matched)
        rows[group+'/'+case] = retained[case] = row
    assert used==set(labels)
    incomplete = {case for case in ids if not rows['first/'+case]['complete']}
    assert {k.split('/')[1] for k in rows if k.startswith('repeat/')}==incomplete
    conclusions = {}
    for case in ids:
        row = retained[case]
        eligible = retained['control']['eligible'] and row['eligible']
        conclusions[case] = dict(eligible=eligible, first_end=row['first_end'], first_life=row['first_life'],
            best=row['best'], crashes=len(row['crash_frames']),
            improved_opening=eligible and row['first_end']>original_row['first_end'] and row['first_life']>original_row['first_life'])
    return dict(original=original_row, attempts=rows, conclusions=conclusions)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('root','original','source','kit'):
        p.add_argument(name,type=Path)
    p.add_argument('--check',action='store_true')
    p.add_argument('--cards',action='store_true')
    a=p.parse_args()
    if a.cards:
        races=[('archived','selected',a.original)]+[(g,k,d/(ROAD+'-player')) for g,k,d in attempts(a.root)]
        sheet(a.root,HERE/'scorecards.png',races=races)
    else:
        result=outcome(a.root.resolve(),a.original.resolve(),a.source.resolve(),a.kit.resolve())
        if a.check:
            assert read(HERE/'results.json')==result
        else:
            save(HERE/'results.json',result)
        print(result['conclusions'])
