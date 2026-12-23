"""Reconcile every invoked stripe comparison with the keys in the native game receipt."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'visible-lookahead'))
from pair import inspect, read, save


def check_road(folder, policy, builds):
    from race_score import read_race_score, read_racing_line

    observed = []
    calls = []
    original_count = policy.racing_scored_ticks
    original_step = policy.Agent.step

    def count(x, directions, center):
        result = original_count(x, directions, center)
        points = []
        for direction in directions:
            move = int(direction == 2) - int(direction == 1)
            x = min(247, max(8, x + move * policy.TRACK_SPEED))
            points.append(x)
        assert result == sum(center - 7 <= px <= center + 7 for px in points)
        calls.append(dict(plan=list(directions), x=points, scored=result, center=center))
        return result

    def step(player, obs, tools):
        calls.clear()
        reply = original_step(player, obs, tools)
        if calls:
            first, wide = calls
            assert first['center'] == wide['center']
            use = wide['scored'] >= first['scored']
            plan = (wide if use else first)['plan']
            keys = ([], ['ArrowLeft'], ['ArrowRight'], ['ArrowUp'], ['ArrowDown'])
            assert reply.tool == 'sequence' and reply.params == {
                'steps': policy.race_key_steps(keys[d] for d in plan)
            }
            observed.append(
                dict(
                    frame=obs.frame,
                    picture=sha256(obs.image).hexdigest(),
                    used_wider=use,
                    ordinary=first,
                    wider=wide,
                )
            )
        return reply

    with patch.object(policy, 'racing_scored_ticks', count), patch.object(policy.Agent, 'step', step):
        replay = inspect(folder, 'trial', replay_only=True, builds=builds)
    assert replay['matches'] == len(replay['choices'])
    pictures = {}
    for line in (folder / 'packets.jsonl').read_bytes().splitlines():
        for seconds, key in json.loads(line)['frames']:
            assert pictures.setdefault(round(seconds * 20), key) == key
    for change in observed:
        plan = change['wider'] if change['used_wider'] else change['ordinary']
        samples = []
        for offset, x in enumerate(plan['x'], len(plan['x']) + 1):
            frame = change['frame'] + offset
            key = pictures.get(frame)
            stripe = None
            if key is not None:
                raw = (folder / 'pictures' / (key + '.jpg')).read_bytes()
                assert sha256(raw).hexdigest() == key
                image = policy.track_image(raw)
                if read_race_score(image)[0] == 'racing':
                    stripe = read_racing_line(image)
            samples.append(
                dict(frame=frame, picture=key, stripe=stripe, projected_on=abs(x - plan['center']) <= 7)
            )
        change['camera_after_reply'] = samples
    return dict(decisions=replay['matches'], comparisons=observed)


def measure(root, players):
    sys.path[:0] = [str(players / 'trial'), str(players / 'kit')]
    import agent

    builds = read(HERE / 'builds.json')
    assert sha256(Path(agent.__file__).read_bytes()).hexdigest() == builds['trial']['agent']
    repeats = read(HERE / 'repeats.json') if (HERE / 'repeats.json').exists() else {}
    data = {}
    for group, roads in read(HERE / 'courses.json').items():
        for road in roads:
            batch = group + '-repeat' if road in repeats.get(group, []) else group
            race = root / batch / road / (road + '-trial')
            assert read(race / 'practice.json')['notebook_sha256'] == builds['trial']['notebook']
            data[road] = check_road(race, agent, builds)
    return data


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('recordings', type=Path)
    cli.add_argument('players', type=Path)
    cli.add_argument('--check', action='store_true')
    args = cli.parse_args()
    data = measure(args.recordings.resolve(), args.players.resolve())
    if args.check:
        assert data == read(HERE / 'stripe-decisions.json')
    else:
        save(HERE / 'stripe-decisions.json', data)
    flags = [c['used_wider'] for road in data.values() for c in road['comparisons']]
    print(len(flags), 'eligible changes;', sum(flags), 'wider turns retained')
