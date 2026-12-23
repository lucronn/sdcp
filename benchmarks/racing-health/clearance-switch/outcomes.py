"""Check the four race histories against each early parent and read the pictured scores."""
import argparse
from hashlib import sha256
from pathlib import Path
import sys

from switch import CASES, HERE, HEALTH, PARENTS, ROADS, ROLES, read, save
from cutoffs import cutoffs

sys.path.insert(0, str(HEALTH / 'right-turn-clearance'))
from score import cards, inspect_race, parsed, steering


def attempts(root):
    for case in CASES:
        yield 'first', case, root/'first'/case
    if (HERE/'repeats.json').exists():
        for case in read(HERE/'repeats.json'):
            yield 'repeat', case, root/'repeat'/case


def keys(race):
    result = {}
    for row in parsed(race, 'packets.jsonl'):
        for tick in range(row['frame'], row['frame'] + 4):
            active = [step['keys'] for step in row['program']
                      if step['start_frame'] <= tick < step['end_frame']]
            assert len(active) <= 1
            result[tick] = active[0] if active else []
    return result


def pictured_state(race, turn, agent, read_line):
    picture = turn['image_sha256']
    jpeg = (race/'pictures'/(picture + '.jpg')).read_bytes()
    assert sha256(jpeg).hexdigest() == picture
    image = agent.track_image(jpeg)
    colors = agent.race_colors(image)
    car = agent.track_player(colors.car, colors.filled)
    return dict(frame=turn['frame'], picture=picture, car=list(car) if car else None,
                stripe=read_line(image), score=turn['race_score'])


def first_change(path, parent, actual, race, turns, agent, read_line):
    frame = path['first_different_request']
    if frame is None or frame not in turns:
        return None
    state = pictured_state(race, turns[frame], agent, read_line)
    state.update(same_picture=path['picture_at_request'] == [state['picture'], state['picture']],
                 parent_keys=[parent.get(f) for f in range(frame+4, frame+8)],
                 switched_keys=[actual.get(f) for f in range(frame+4, frame+8)])
    return state


def outcomes(root, originals, players):
    sys.path[:0] = [str(players/'release'), str(players/'kit')]
    import agent
    from race_score import read_race_score, read_racing_line

    cuts = cutoffs(originals)
    assert cuts == read(HERE/'cutoffs.json')
    parent_ids = read(PARENTS/'builds.json')
    identities = read(HERE/'builds.json')
    labels = read(HERE/'labels.json')
    used = set()

    def score(folder, role, identity, name, seed):
        race = folder/(name + '-' + role)
        used.update(card['score_crop'] for card, _ in cards(race))
        row = inspect_race(folder, role, identity, labels, agent, read_race_score, road=name, seed=seed)
        row['first_score'] = (row['cards'] + [row['final']])[0]
        row['first_end'] = (row['crash_frames'] + [2400])[0]
        return row

    prior = read(PARENTS/'primary.json')
    archived = {}
    for road, seed in ROADS.items():
        for role in ROLES:
            row = score(originals/road, role, parent_ids[role], road, seed)
            saved = prior['roads'][road][role]
            for key in ('best', 'cards', 'crash_frames', 'final', 'layout', 'controls', 'complete'):
                assert row[key] == saved[key]
            assert row['complete']
            archived[road, role] = keys(originals/road/(road + '-' + role))

    records = {}
    retained = {}
    for group, case, folder in attempts(root):
        road, mode = case.split('-')
        host = read(folder/'host.json')
        assert (host['os'], host['machine']) == ('Linux', 'x86_64')
        assert host['stage']['notebook'] == parent_ids['release']['notebook']
        assert host['stage']['verified_files'] == 102
        assert host['order'][0] == CASES[case][2] and set(host['order']) == set(ROLES)
        assert read(folder/'builds.json') == identities[case]
        rows = {}
        cutoff = cuts[road]['frame']
        for role in ROLES:
            race = folder/(case + '-' + role)
            row = score(folder, role, identities[case][role], case, ROADS[road])
            paths = {p: steering(originals/road/(road + '-' + p), race) for p in ROLES}
            path = paths[role]
            original_keys = archived[road, role]
            actual = keys(race)
            key_diff = next((f for f in sorted(original_keys.keys() | actual.keys())
                             if actual.get(f) != original_keys.get(f)), None)
            turns = {t['frame']: t for t in parsed(race, 'turns.jsonl')}
            turn = turns.get(cutoff, {})
            expected = cuts[road]['parents'][role]
            picture_matches = turn.get('image_sha256') == expected['picture']
            score_at_cut = turn.get('race_score')
            if mode == 'control':
                late = role
                matches = path['differing_requests'] == path['differing_pictures'] == 0 and key_diff is None
            else:
                late = 'trial' if role == 'release' else 'release'
                request, picture = path['first_different_request'], path['first_different_picture']
                # A new reply after the cutoff can first apply at cutoff+8 and appear at cutoff+9.
                matches = ((request is None or request > cutoff) and (picture is None or picture > cutoff+8)
                           and (key_diff is None or key_diff >= cutoff+8))
            eligible = (row['complete'] and matches and picture_matches and score_at_cut == expected['score']
                        and row['layout'] == prior['roads'][road][role]['layout'])
            rows[role] = dict(race=row, early=role, late=late, eligible=eligible, comparison=paths,
                              first_changed_key=key_diff, picture_matches=picture_matches, score_at_cut=score_at_cut,
                              at_cut=pictured_state(race, turn, agent, read_racing_line) if turn else None,
                              first_change=first_change(path, original_keys, actual, race, turns, agent, read_racing_line))
        records[group + '/' + case] = rows
        retained[case] = rows

    assert used == set(labels)
    repeats = read(HERE/'repeats.json') if (HERE/'repeats.json').exists() else []
    assert set(repeats) == {case for case in CASES
                            if not all(r['race']['complete'] for r in records['first/' + case].values())}
    conclusions = {}
    for road in ROADS:
        combinations = {}
        for mode in ('control', 'switch'):
            for r in retained[road + '-' + mode].values():
                d = r['race']
                values = {k: d[k] for k in ('first_end', 'first_score', 'best', 'final', 'total')}
                values.update(eligible=r['eligible'], score_at_cut=r['score_at_cut'], crashes=len(d['crash_frames']))
                combinations[r['early'] + '-' + r['late']] = values
        conclusions[road] = dict(eligible=all(r['eligible'] for r in combinations.values()), combinations=combinations)
    return dict(attempts=records, conclusions=conclusions)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('root', 'originals', 'players'):
        parser.add_argument(key, type=Path)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    result = outcomes(args.root.resolve(), args.originals.resolve(), args.players.resolve())
    if args.check:
        assert read(HERE/'results.json') == result
    else:
        save(HERE/'results.json', result)
    print(result['conclusions'])
