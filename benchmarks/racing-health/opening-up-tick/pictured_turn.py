"""Measure the original and revised four-tick paths on the shared opening picture."""
import argparse
from hashlib import sha256
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent / 'racing-side-clearance'
sys.path.insert(0, str(HERE.parent / 'visible-lookahead'))
from pair import inspect, read, save


def footprint(player, obs, speed, directions, hazards, pickups, agent):
    grid = obs.info['grid_frames']
    x, y = player[:2]
    for frame in range(obs.frame, obs.frame + grid):
        x, y = agent.track_position_at_tick(x, y, obs.program, frame)
    moves = ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1))
    samples = []
    for offset, direction in enumerate(directions, 1):
        dx, dy = moves[direction]
        x = min(247, max(8, x + dx*agent.TRACK_SPEED))
        y = min(249, max(8, y + dy*agent.TRACK_SPEED))
        row = y - round((offset+grid)*speed)
        normal = hazards.crop((x-8, row-8, x+9, row+9)).histogram()[255]
        wide = hazards.crop((x-9, row-8, x+10, row+9)).histogram()[255]
        blue = pickups.crop((x-7, row-7, x+8, row+8)).histogram()[255]
        samples.append(dict(x=x, y=y, row=row, normal=normal, side=wide-normal, pickup=blue))
    return samples


def measure(race, players):
    sys.path[:0] = [str(players/'trial'), str(players/'kit')]
    import agent
    target = read(HERE/'choices.json')['o']
    builds = read(PARENT/'builds.json')
    assert sha256((players/'trial/agent.py').read_bytes()).hexdigest() == builds['trial']['agent']
    found = {}
    solver = agent.track_course

    def trace(line, hazards, pickups, player, obs, speed, **kwargs):
        directions = solver(line, hazards, pickups, player, obs, speed, **kwargs)
        if obs.frame == target['frame']:
            assert sha256(obs.image).hexdigest() == target['picture']
            clean = pickups.copy()
            px, py = player[:2]
            clean.paste(0, (px-8, py-8, px+9, py+9))
            role = 'trial' if kwargs.get('hazard_half_width') == 9 else 'release'
            expected_keys = ([], ['ArrowLeft'], ['ArrowRight'], ['ArrowUp'], ['ArrowDown'])
            assert [expected_keys[d] for d in directions] == target[role]['keys']
            found[role] = footprint(player, obs, speed, directions, hazards, clean, agent)
        return directions

    with patch.object(agent, 'track_course', trace):
        replay = inspect(race, 'trial', replay_only=True, builds=builds)
    assert replay['matches'] == len(replay['choices']) == 599 and set(found) == {'release', 'trial'}
    return dict(frame=target['frame'], picture=target['picture'], verified_choices=replay['matches'], paths=found)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('race', type=Path)
    parser.add_argument('players', type=Path)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    data = measure(args.race.resolve(), args.players.resolve())
    if args.check:
        assert data == read(HERE/'pictured-turn.json')
    else:
        save(HERE/'pictured-turn.json', data)
    print(data['paths'])
