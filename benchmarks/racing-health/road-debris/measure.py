"""Check photographed scores, matched camera histories and the registered selection criteria."""
import argparse
from hashlib import sha256
from pathlib import Path
import sys

from race import COURSES, HERE, PROBES, REPEATS, RESERVE, read, save
sys.path.insert(0, str(RESERVE))
from assess import across_lives, cards, parsed, steering
from card_sheet import sheet
from t_assess import keys_at


def races(root):
    for name in COURSES:
        for role in ('release', 'trial'):
            yield name, role, root / name / (name + '-' + role)
    for case in (*PROBES, *REPEATS):
        yield case, 'player', root / case / 's-player'


def score(folder, role, seconds, seed, identity, labels, track_image, read_race_score):
    audit = read(folder.parent / (role + '-audit.json'))
    practice = read(folder / 'practice.json')
    assert audit['seconds'] == practice['game_s'] == seconds
    assert (practice.get('practice_racing_layout') or {}).get('seed') == seed
    assert (audit['book'], practice['source_sha256']) == (identity['notebook'], identity['agent'])
    assert audit['raw'] is None and audit['saved'] == 0 and audit['drawn'] == seconds * 20
    missing = audit['decision_grid']['unobserved_points']
    assert audit['turns'] == audit['matched'] == seconds * 5 - 1 - missing
    if audit['complete']:
        assert missing == 0 and audit['camera_frames'] == audit['turns'] * 4
    peak = practice['racing_peak_picture']
    raw = (folder / peak['image']).read_bytes()
    assert sha256(raw).hexdigest() == peak['sha256']
    assert read_race_score(track_image(raw)) == ('racing', audit['hud_best']) == ('racing', peak['score'])
    pictured = []
    for (card, _), frame, automatic in zip(cards(folder), audit['crash_frames'], audit['printed_scores'], strict=True):
        points = labels[card['score_crop']]
        assert isinstance(points, int) and points >= 0 and automatic in (None, points)
        assert 0 <= card['frame'] - frame < 4
        pictured.append(points)
    assert len(pictured) == audit['crashes']
    lives = across_lives(folder, pictured, track_image, read_race_score)
    return dict(best=max([peak['score'], *pictured]), crashes=audit['crashes'], cards=pictured,
                first_life=pictured[0] if pictured else lives['final_score'], all_lives=lives,
                crash_frames=audit['crash_frames'], controls=audit['matched'], complete=audit['complete'],
                missing=missing, layout=audit['layout'])


def compare(root, old_race, players):
    sys.path[:0] = [str(players / 'release'), str(players / 'kit')]
    from agent import track_image
    from race_score import read_race_score
    entrants = read(HERE / 'builds.json')
    probes = read(HERE / 'diagnostics.json')
    labels = read(HERE / 'card-labels.json')
    choices = read(HERE / 'choices.json')
    prior = read(RESERVE / 'committed-return/results.json')['roads']
    known_layouts = {row['release']['layout'] for row in prior.values()}
    for study in ('refill-value', 'last-clear-turn'):
        known_layouts.update(row['release']['layout'] for row in read(HERE.parent / study / 'results.json')['roads'].values())
    used = set()
    rows, diagnostics, paths = {}, {}, {}
    for name, role, folder in races(root):
        case = REPEATS.get(name, name)
        host = read(folder.parent / 'host.json')
        assert host['os'] == 'Linux' and host['machine'] == 'x86_64'
        assert host['stage']['verified_files'] == 102 and host['stage']['notebook'] == entrants['release']['notebook']
        seed, seconds, first = COURSES.get(name, COURSES['s'])
        identity = probes[case] if role == 'player' else entrants[role]
        used.update(c['score_crop'] for c, _ in cards(folder))
        row = score(folder, role, seconds, seed, identity, labels, track_image, read_race_score)
        if name == 'y':
            assert row['layout'] not in known_layouts
        else:
            assert row['layout'] == prior[name if name in COURSES else 's']['release']['layout']
        if role == 'player':
            assert host['case'] == case and read(folder.parent / 'builds.json') == {'player': identity}
            row['attempt'] = 2 if name in REPEATS else 1
            path = steering(old_race, folder)
            if name == 'control':
                row['matches_original'] = path['differing_requests'] == path['differing_pictures'] == 0
            else:
                tick = int(case.removeprefix('key'))
                choice = choices[str(tick)]
                turn = next((r for r in parsed(folder, 'turns.jsonl') if r['frame'] == tick), {})
                queued = keys_at(folder, tick)
                dirs = ([], ['ArrowLeft'], ['ArrowRight'], ['ArrowUp'], ['ArrowDown'])
                row['request'] = tick
                row['matches_registered_picture'] = turn.get('image_sha256') == choice['image']
                row['matches_substitution'] = [turn.get('tool'), turn.get('params')] == choice['cleaned']
                row['accepted_keys'] = queued
                original_keys = keys_at(old_race, tick)
                replacement = [dirs[m] for m in choice['moves']['both']]
                changed_key = next(i for i, (old, new) in enumerate(zip(original_keys, replacement, strict=True)) if old != new)
                first_effect = tick + 5 + changed_key
                row['original_keys'] = original_keys
                row['first_possible_changed_picture'] = first_effect
                row['queue_matches'] = queued == replacement
                row['matches_prefix'] = path['first_different_request'] == tick and path['matched_prior_pictures'] >= first_effect - 1
            row['steering'] = path
            diagnostics[name] = row
        else:
            assert host['order'] == [first, 'trial' if first == 'release' else 'release']
            rows.setdefault(name, {})[role] = row
    assert set(labels) == used
    for name, pair in rows.items():
        assert pair['release']['layout'] == pair['trial']['layout']
        paths[name] = steering(root / name / (name + '-release'), root / name / (name + '-trial'))
    checks = {'clocks': all(r['complete'] for p in rows.values() for r in p.values()),
              's_crash_free': rows['s']['trial']['crashes'] == 0}
    for name, pair in rows.items():
        trial, release = pair['trial'], pair['release']
        checks[name + '_points'] = trial['best'] > release['best'] if name == 't' else trial['best'] >= release['best']
        checks[name + '_crashes'] = trial['crashes'] <= release['crashes']
    totals = {role: {k: sum(p[role][k] for p in rows.values()) for k in ('best', 'crashes', 'controls', 'missing')}
              for role in entrants}
    return dict(roads=rows, totals=totals, paths=paths, diagnostics=diagnostics, checks=checks, advances=all(checks.values()))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('root', 'prior', 'players'):
        p.add_argument(name, type=Path)
    p.add_argument('--cards', action='store_true')
    p.add_argument('--check', action='store_true')
    a = p.parse_args()
    if a.cards:
        sheet(a.root.resolve(), HERE / 'scorecards.png', races=list(races(a.root.resolve())))
    else:
        data = compare(a.root.resolve(), a.prior.resolve(), a.players.resolve())
        if a.check:
            assert read(HERE / 'results.json') == data
        else:
            save(HERE / 'results.json', data)
        print(data['checks'], data['advances'])
