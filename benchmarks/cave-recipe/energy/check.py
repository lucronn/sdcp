"""Reconcile both dates, the first changed decision and the pictures behind the early purchase."""

import json
from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parents[1] / 'cave-building-spend'
sys.path.insert(0, str(PRIOR))
from verify import read, summarize
from fields import read_number

sys.path.insert(0, str(PRIOR.parent / 'cave-practice-readback'))
from public_observer import CAVE_SITE, CAVE_RECIPES, cave_tooltip, read_scene, applied


def comparison(parent, trial):
    old, new = parent['turns'], trial['turns']
    assert parent['practice']['seed'] == trial['practice']['seed']
    assert parent['practice']['practice_date'] == trial['practice']['practice_date']
    assert len(old) == len(new) == 299
    first = None
    pictures = actions = 0
    for a, b in zip(old, new, strict=True):
        assert a['frame'] == b['frame']
        image_equal = a['image_sha256'] == b['image_sha256']
        action_equal = (a['tool'], a['params']) == (b['tool'], b['params'])
        if first is None:
            if image_equal:
                pictures += 1
            if not (image_equal and action_equal):
                first = dict(frame=b['frame'], seconds=b['seconds'], same_picture=image_equal,
                             control=[a['tool'], a['params']], trial=[b['tool'], b['params']])
        actions += action_equal
    return dict(identical_picture_prefix=pictures, matching_actions=actions, first_difference=first)


def original(turn):
    key = turn['image_sha256']
    raw = (HERE / 'pictures' / (key + '.jpg')).read_bytes()
    assert sha256(raw).hexdigest() == key
    scene, image, hud = read_scene(raw)
    assert scene == 'battle'
    balances = [read_number(hud, x, practice=True) for x in (123, 416, 749)]
    return image, balances


def verify_smelter(trial, change):
    by_frame = {turn['frame']: (turn, step)
                for turn, step in zip(trial['turns'], trial['policy'], strict=True)}
    fork = change['frame']
    turn, step = by_frame[fork]
    assert change['same_picture'] and change['control'][0] == 'click' and turn['tool'] == 'move'
    target = step['after']
    assert target['action'] == 'inspect site'
    point = target['point']
    remembered = max(t for t, (_, s) in by_frame.items() if t < fork
                     and (s['before'] or {}).get('action') == 'inspect site'
                     and s['before']['point'] == point
                     and s['before']['time'] != (s['after'] or {}).get('time'))
    assert by_frame[remembered][0]['seconds'] < turn['seconds'] < by_frame[remembered][0]['seconds'] + 6
    q = min(t for t, (r, s) in by_frame.items() if t > fork and r['tool'] != 'skip')
    offer_turn, offer_step = by_frame[q]
    assert offer_turn['tool'] == 'press_key' and offer_turn['params'] == {'key': 'q'}
    assert offer_step['before']['point'] == point and offer_step['before']['time'] == turn['seconds']
    grid = turn['grid_frames']
    for frame in range(fork + grid, q + 1, grid):
        response, _ = by_frame[frame]
        assert applied(response['previous'], 'move' if frame == fork + grid else 'skip', frame - grid, frame)
    seen = []
    for frame in (remembered, q):
        r, s = by_frame[frame]
        image, balances = original(r)
        hover = s['before']['hover']
        px, py = s['held']['pointer']
        assert [round(px * 960 / 1600), round(py * 540 / 900)] == hover
        assert cave_tooltip(image, hover, (8, 34), CAVE_SITE) == 'site'
        assert cave_tooltip(image, hover, (64, 56), CAVE_RECIPES) == 'smelter'
        assert balances == s['balances'][-1]
        seen.append(dict(seconds=r['seconds'], balances=balances, image=r['image_sha256']))
    assert seen[0]['balances'][0] < 3
    assert all(b >= price for b, price in zip(seen[1]['balances'], (3, 2, 5)))
    spend = next(p for p in trial['practice']['cave_builds']['verified'] if p['frame'] == q)
    end = spend['observed_frame']
    grid = offer_turn['grid_frames']
    for frame in range(q + grid, end + 1, grid):
        r, _ = by_frame[frame]
        assert applied(r['previous'], 'press_key' if frame == q + grid else 'skip', frame - grid, frame)
    final, _ = by_frame[end]
    _, after = original(final)
    assert spend['recipe'] == 'smelter' and after[2] == spend['stone_after'] == seen[1]['balances'][2] - 5
    assert [b - a for b, a in zip(seen[1]['balances'], after)] == [3, 2, 5]
    return dict(point=point, previous_offer=seen[0], early_revisit=turn['seconds'],
                purchase_offer=seen[1], payment=dict(seconds=final['seconds'], balances=after,
                                                    image=final['image_sha256']))


def main():
    ids = HERE / 'identity.json'
    assert sha256((HERE / 'revisit.patch').read_bytes()).hexdigest() == read(ids)['patch']
    september = read(HERE / 'games/september-control.json.gz')
    archived = read(PRIOR / 'games/mac-september-parent.json.gz')
    reproduced = comparison(archived, september)
    assert reproduced['first_difference'] is None
    result = {'september_control_repeat': reproduced}
    for date, parent in [('september', september), ('march', read(PRIOR / 'games/mac-parent.json.gz'))]:
        name = date + '-trial'
        trial = read(HERE / 'games' / (name + '.json.gz'))
        old = (summarize('september-control', games=HERE/'games', identity=ids, role='parent')
               if date == 'september' else summarize('mac-parent'))
        new = summarize(name, games=HERE/'games', identity=ids, role='candidate')
        paired = comparison(parent, trial)
        keys = ('date', 'steps', 'missed', 'errors', 'battle_seconds', 'digs', 'buildings', 'organizer_score')
        result[date] = dict(control={k: old[k] for k in keys}, trial={k: new[k] for k in keys},
                            comparison=paired)
        if date == 'september':
            result['first_purchase'] = verify_smelter(trial, paired['first_difference'])
    return result


if __name__ == '__main__':
    print(json.dumps(main(), indent=2))
