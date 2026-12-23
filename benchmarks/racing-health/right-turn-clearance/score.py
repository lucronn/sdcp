"""Check steering against the accepted program, photographed scorecards and car readings."""
import argparse
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

from race import HERE, HEALTH, ROAD, read, save
sys.path.insert(0, str(HEALTH / 'return-reserve'))
from assess import across_lives, cards, parsed, steering
from card_sheet import sheet
from t_assess import keys_at
from race_packets import CATALOG, restore


def attempts(root):
    for name in ('control', *read(HERE / 'choices.json')):
        yield 'first', name, root / 'first' / name
    if (HERE / 'repeats.json').is_file():
        for name in read(HERE / 'repeats.json'):
            yield 'repeat', name, root / 'repeat' / name


def inspect_race(folder, role, identity, labels, agent, read_score, *, road=ROAD, seed=680443):
    race = folder / (road + '-' + role)
    receipt = read(race / 'practice.json')
    audit = read(folder / (role + '-audit.json'))
    assert receipt['practice_racing_layout']['seed'] == seed
    assert receipt['game_s'] == audit['seconds'] == 120 and audit['drawn'] == 2400
    assert receipt['notebook_sha256'] == audit['book'] == identity['notebook']
    assert receipt['source_sha256'] == identity['agent']
    assert audit['matched'] == audit['turns'] == 599 - audit['decision_grid']['unobserved_points']
    assert audit['raw'] is None and audit['saved'] == 0
    if audit['complete']:
        assert audit['matched'] == 599 and audit['camera_frames'] == 2396
    points = []
    for (card, _), crash, automatic in zip(cards(race), audit['crash_frames'], audit['printed_scores'], strict=True):
        value = labels[card['score_crop']]
        assert type(value) is int and value >= 0 and automatic in (None, value)
        assert 0 <= card['frame'] - crash < 4
        points.append(value)
    assert len(points) == audit['crashes']
    peak = receipt['racing_peak_picture']
    raw = (race / peak['image']).read_bytes()
    assert sha256(raw).hexdigest() == peak['sha256']
    scene, displayed = read_score(agent.track_image(raw))
    assert displayed == peak['score'] == audit['hud_best']
    assert scene == 'racing' or (scene == 'menu' and displayed in points)
    lives = across_lives(race, points, agent.track_image, read_score)
    return dict(complete=audit['complete'], controls=audit['matched'], pictures=audit['camera_frames'],
                layout=audit['layout'], crash_frames=audit['crash_frames'], cards=points,
                final=lives['final_score'], best=max([displayed, *points]), total=lives['total'])


def car_readings(race, frames, agent):
    driver = agent.Agent()
    catalog = None
    result = {}
    @lru_cache(maxsize=32)
    def jpeg(key):
        data = (race / 'pictures' / (key + '.jpg')).read_bytes()
        assert sha256(data).hexdigest() == key
        return data
    for packet in parsed(race, 'packets.jsonl'):
        frame = packet['frame']
        if frame > max(frames):
            break
        catalog = packet.get(CATALOG, catalog)
        obs = SimpleNamespace(**restore(packet, catalog, jpeg))
        if frame in frames:
            observations = []
            reader = agent.track_player
            def observed(*args):
                value = reader(*args)
                observations.append(value)
                return value
            with patch.object(agent, 'track_player', observed):
                driver.step(obs, catalog)
            player = observations[-1] if observations else None
            result[str(frame)] = dict(image=packet['image'], car=list(player) if player else None)
        else:
            driver.step(obs, catalog)
    return result


def right_keys(count):
    return [['ArrowRight']] * count + [[]] * (4 - count)


def approach_pictures(original, agent):
    """Read consecutive participant pictures independently, including those between replies."""
    frames = {round(seconds * 20): key for p in parsed(original, 'packets.jsonl')
              for seconds, key in p['frames']}
    result = {}
    for frame in (892, 893, 894, 1808, 1809, 1810):
        key = frames[frame]
        raw = (original/'pictures'/(key + '.jpg')).read_bytes()
        assert sha256(raw).hexdigest() == key
        colors = agent.race_colors(agent.track_image(raw))
        car = agent.track_player(colors.car, colors.filled)
        result[str(frame)] = dict(image=key, car=list(car) if car else None)
    return result


def compare(root, original, source, kit):
    sys.path[:0] = [str(source), str(kit)]
    import agent
    from race_score import read_race_score
    builds = read(HERE / 'builds.json')
    target = read(HERE / 'choices.json')
    labels = read(HERE / 'labels.json')
    windows = {row['overlap_frame'] + offset for row in target.values() for offset in (0, 4, 8)}
    baseline = inspect_race(original.parent, 'trial', builds['control'], labels, agent, read_race_score)
    assert baseline['complete'] and baseline['cards'] == [259, 258] and baseline['crash_frames'] == [918, 1835]
    baseline['readings'] = car_readings(original, windows, agent)
    baseline['native_approaches'] = approach_pictures(original, agent)
    used = {c['score_crop'] for c, _ in cards(original)}
    results = {}
    for group, case, folder in attempts(root):
        race = folder / (ROAD + '-player')
        host = read(folder / 'host.json')
        assert (host['case'], host['os'], host['machine']) == (case, 'Linux', 'x86_64')
        assert host['stage']['verified_files'] == 102 and host['stage']['notebook'] == builds['control']['notebook']
        assert read(folder / 'builds.json') == {'player': builds[case]}
        row = inspect_race(folder, 'player', builds[case], labels, agent, read_race_score)
        assert row['layout'] == baseline['layout']
        used.update(c['score_crop'] for c, _ in cards(race))
        path = steering(original, race)
        row['comparison'] = path
        if case == 'control':
            row['eligible'] = row['complete'] and path['differing_requests'] == path['differing_pictures'] == 0
        else:
            t = target[case]
            tick = t['frame']
            current = keys_at(original, tick)
            assert current == right_keys(t['original_right_ticks'])
            wanted = right_keys(t['right_ticks'])
            index = next(i for i in range(4) if current[i] != wanted[i])
            effect = tick + 5 + index
            turn = next((x for x in parsed(race, 'turns.jsonl') if x['frame'] == tick), {})
            accepted = keys_at(race, tick)
            row.update(request_frame=tick, accepted=accepted, first_possible_effect=effect)
            row['eligible'] = (row['complete'] and accepted == wanted and turn.get('image_sha256') == t['image']
                and [turn.get('tool'), turn.get('params')] == ['sequence', {'steps': agent.race_key_steps(wanted)}]
                and path['first_different_request'] == tick and path['matched_prior_requests'] == tick // 4 - 1
                and path['matched_prior_pictures'] >= effect - 1)
            if row['eligible']:
                life = t['life'] - 1
                assert row['crash_frames'][:life] == baseline['crash_frames'][:life]
                assert row['cards'][:life] == baseline['cards'][:life]
                end = (row['crash_frames'] + [2400])[life]
                score = (row['cards'] + [row['final']])[life]
                row.update(life=t['life'], end=end, points=score, improved=(
                    end > baseline['crash_frames'][life] and score > baseline['cards'][life]))
                row['readings'] = car_readings(race, {t['overlap_frame'] + i for i in (0, 4, 8)}, agent)
                start = t['overlap_frame'] - 8
                row['approach_programs'] = {str(f): keys_at(race, f) for f in range(start, start + 25, 4)}
        results[group + '-' + case] = row
    assert used == set(labels)
    selected = {case: results.get('repeat-' + case, results['first-' + case]) for case in builds}
    comparable = selected['control']['eligible']
    return dict(original=baseline, cases=results, control_reproduced=comparable,
                improved=[name for name, row in selected.items() if comparable and row.get('improved')])


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('root', 'original', 'source', 'kit'):
        cli.add_argument(name, type=Path)
    cli.add_argument('--cards', action='store_true')
    cli.add_argument('--check', action='store_true')
    args = cli.parse_args()
    root, original, source, kit = [getattr(args, n).resolve() for n in ('root','original','source','kit')]
    if args.cards:
        races = [('archived','selected',original)] + [(g,n,p/(ROAD+'-player')) for g,n,p in attempts(root)]
        sheet(root, HERE/'scorecards.png', races=races)
    else:
        result = compare(root, original, source, kit)
        if args.check:
            assert result == read(HERE/'results.json')
        else:
            save(HERE/'results.json', result)
        print([(n, r['eligible'], r.get('end'), r.get('points'), r['best'], r['crash_frames'])
               for n, r in result['cases'].items()])
