"""Apply the participant to recorded organizer packets and count pictured stripe ticks."""
import argparse
from contextlib import nullcontext
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'visible-cap'))
from race_packets import CATALOG, restore


def read(path):
    return json.loads(path.read_bytes())


def replay(race, *, last=None, verify_all=True, include_car=False, health_aware=False):
    import agent

    original = agent.keep_wider_racing_turn
    side_contacts = agent.racing_side_contacts
    calls = []
    cars = []

    def see_car(mask, player, obs, speed, directions):
        cars.append(player)
        return side_contacts(mask, player, obs, speed, directions)

    def record(x, center, ordinary, wider, sustained, clear, *health):
        chosen = original(x, center, ordinary, wider, sustained, clear, *health)
        ticks = [agent.racing_scored_ticks(x, program, center) for program in (ordinary, wider)]
        old_vertical = ordinary.count(4) - ordinary.count(3)
        new_vertical = wider.count(4) - wider.count(3)
        parent_would_widen = ticks[1] >= ticks[0] or (
            sustained and clear == len(wider) and new_vertical <= old_vertical)
        calls.append(dict(ordinary=list(ordinary), wider=list(wider), stripe_ticks=ticks,
                          parent_would_widen=parent_would_widen, took_wide=chosen))
        if include_car:
            assert len(cars) == 2 and cars[0] == cars[1]
            x, y, fill = cars[0]
            if health_aware:
                assert health == (fill,)
            calls[-1]['pictured_car'] = dict(x=x,y=y,health_fill=fill)
        return chosen

    @lru_cache(maxsize=64)
    def photo(key):
        data = (race / 'pictures' / (key + '.jpg')).read_bytes()
        assert sha256(data).hexdigest() == key
        return data

    policy = agent.Agent()
    catalog = None
    events = []
    replies = 0
    turns = (race / 'turns.jsonl').read_bytes().splitlines()
    packets = (race / 'packets.jsonl').read_bytes().splitlines()
    observe_car = patch.object(agent, 'racing_side_contacts', see_car) if include_car else nullcontext()
    with patch.object(agent, 'keep_wider_racing_turn', record), observe_car:
        for wire, logged in zip(packets, turns, strict=True):
            packet, turn = json.loads(wire), json.loads(logged)
            catalog = packet.get(CATALOG, catalog)
            obs = SimpleNamespace(**restore(packet, catalog, photo))
            assert (obs.frame, packet['image']) == (turn['frame'], turn['image_sha256'])
            calls.clear()
            cars.clear()
            action = policy.step(obs, catalog)
            actual = [action.tool, action.params]
            if verify_all or obs.frame != last:
                assert actual == [turn['tool'], turn['params']]
            replies += 1
            for call in calls:
                events.append(dict(frame=obs.frame, picture=packet['image'], **call))
            if obs.frame == last:
                assert len(calls) == 1
                return dict(replies=replies, actual=actual, **events[-1])
    assert last is None and replies == 599
    excluded = []
    retained = []
    for event in events:
        old, new = event['stripe_ticks']
        exceeded = 2 * (old - new) > len(event['wider'])
        low = health_aware and event['pictured_car']['health_fill'] <= .5
        assert event['took_wide'] == (event['parent_would_widen'] and (not exceeded or low))
        if event['parent_would_widen'] and exceeded:
            (retained if low else excluded).append(event)
    result = dict(replayed=replies, evaluated=len(events), over_budget=excluded)
    if health_aware:
        result['kept_at_low_health'] = retained
    return result


def original_choices(recordings, role):
    import agent

    previous = HERE.parent / 'confirm-the-crash'
    builds = read(HERE / 'builds.json')
    assert sha256(Path(agent.__file__).read_bytes()).hexdigest() == builds[role]['agent']
    old = read(previous / 'results.json')
    choices = {}
    for group, name in (('controls','height1'), ('controls','open6'), ('fresh','confirm11')):
        row = old[group]['roads'][name]
        directory = recordings / ('repeat' if 'original_clock' in row else 'roads') / name
        race = directory / f'{name}-release'
        receipt = read(race / 'practice.json')
        assert receipt['notebook_sha256'] == builds['release']['notebook']
        choice = replay(race, last=row['first_different_control'], verify_all=role == 'release')
        choices[str(row['seed'])] = choice
    return choices


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('recordings','source','kit'):
        parser.add_argument(key, type=Path)
    parser.add_argument('role', choices=('release','trial'))
    args = parser.parse_args()
    sys.path[:0] = [str(args.source.resolve()), str(args.kit.resolve())]
    print(json.dumps(original_choices(args.recordings, args.role), indent=2))
