"""Read the candidate's two pictured paths and check which one it actually returned."""
import argparse
from hashlib import sha256
from itertools import groupby
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'visible-lookahead'))
from pair import inspect, read, save


def horizontal(keys):
    return tuple(k for k, _ in groupby(k for k in keys if k in (1, 2)))


def check_road(folder, policy):
    plans = {}
    clearer = policy.side_clear_ticks
    planner = policy.track_course

    def plan(line, hazards, pickups, car, obs, speed, **options):
        result = planner(line, hazards, pickups, car, obs, speed, **options)
        if options.get('hazard_half_width') == 9:
            ordinary = plans[obs.frame]
            assert 0 <= ordinary['original_clear'] < obs.info['grid_frames']
            ordinary['wider'] = list(result or ())
            ordinary['wider_clear'] = clearer(hazards, car, obs, speed, result)
        return result

    def clearance(hazards, car, obs, speed, directions):
        clear = clearer(hazards, car, obs, speed, directions)
        if obs.frame not in plans:
            plans[obs.frame] = dict(original=list(directions), original_clear=clear, picture=sha256(obs.image).hexdigest())
        return clear

    with patch.object(policy, 'track_course', plan), patch.object(policy, 'side_clear_ticks', clearance):
        checked = inspect(folder, 'trial', replay_only=True)
    assert checked['matches'] == len(checked['choices'])
    by_frame = {r['frame']: r for r in checked['choices']}
    changes, rejected = [], []
    eligible = 0
    for frame, entry in plans.items():
        if 'wider' not in entry:
            continue
        eligible += 1
        chosen = by_frame[frame]
        assert chosen['image'] == entry['picture']
        original, wide = entry['original'], entry['wider']
        later = entry['wider_clear'] > entry['original_clear']
        order = horizontal(original) == horizontal(wide)
        selected = wide if later and order else original
        keys = [[], ['ArrowLeft'], ['ArrowRight'], ['ArrowUp'], ['ArrowDown']]
        expected = ['sequence', {'steps':policy.race_key_steps(keys[n] for n in selected)}]
        assert selected and any(selected) and chosen['choice'] == expected
        if later:
            record = dict(frame=frame, **entry)
            (changes if order else rejected).append(record)
    return dict(decisions=len(by_frame), wider_plans=eligible, accepted=changes, direction_rejections=rejected)


def measure(root, players):
    sys.path[:0] = [str(players / 'trial'), str(players / 'kit')]
    import agent
    identity = read(HERE / 'builds.json')['trial']
    assert sha256(Path(agent.__file__).read_bytes()).hexdigest() == identity['agent']
    repeats = read(HERE / 'repeats.json') if (HERE / 'repeats.json').is_file() else {}
    output = {}
    for group, cases in read(HERE / 'courses.json').items():
        for name in cases:
            attempt = group + '-repeat' if name in repeats.get(group, []) else group
            race = root / attempt / name / (name + '-trial')
            assert read(race / 'practice.json')['notebook_sha256'] == identity['notebook']
            output[name] = check_road(race, agent)
    return output


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('recordings', type=Path)
    parser.add_argument('players', type=Path)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    data = measure(args.recordings.resolve(), args.players.resolve())
    if args.check:
        assert data == read(HERE / 'pictured-turns.json')
    else:
        save(HERE / 'pictured-turns.json', data)
    print({key:sum(len(r[key]) for r in data.values()) for key in ('accepted','direction_rejections')})
