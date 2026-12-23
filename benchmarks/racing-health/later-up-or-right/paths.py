"""Compare the two projected footprints with the next four original camera images."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'opening-up-tick'))
from pictured_turn import footprint, inspect, read, save


def pictures(race, tick, agent):
    from race_score import read_race_score, read_racing_line

    recorded = {}
    for packet in (race / 'packets.jsonl').read_bytes().splitlines():
        packet = json.loads(packet)
        recorded.update((round(s * 20), key) for s, key in packet['frames'])
        if tick + 8 in recorded:
            break
    out = []
    for frame in range(tick + 5, tick + 9):
        key = recorded[frame]
        raw = (race / 'pictures' / (key + '.jpg')).read_bytes()
        assert sha256(raw).hexdigest() == key
        picture = agent.track_image(raw)
        colors = agent.race_colors(picture)
        car = agent.track_player(colors.car, colors.filled)
        scene, score = read_race_score(picture)
        out.append(
            dict(
                frame=frame,
                picture=key,
                car=list(car) if car else None,
                scene=scene,
                score=score,
                stripe=read_racing_line(picture) if scene == 'racing' else None,
            )
        )
    return out


def measure(root, players):
    sys.path[:0] = [str(players / 'trial'), str(players / 'kit')]
    import agent

    suite = read(HERE / 'suite.json')
    builds = read(HERE.parent / suite['parents'] / 'builds.json')
    assert sha256(Path(agent.__file__).read_bytes()).hexdigest() == builds['trial']['agent']
    targets = read(HERE / 'choices.json')
    report = {}
    solver = agent.track_course
    for road, (group, _) in suite['roads'].items():
        target = targets[road]
        tick = target['frame']
        folder = root / group / road
        race = folder / (road + '-trial')
        assert read(race / 'practice.json')['notebook_sha256'] == builds['trial']['notebook']
        paths = {}

        def trace(line, hazards, pickups, player, obs, speed, **kwargs):
            directions = solver(line, hazards, pickups, player, obs, speed, **kwargs)
            if obs.frame == tick:
                assert sha256(obs.image).hexdigest() == target['picture']
                assert kwargs.get('queued_contact') is None
                center = agent.scoring_stripe_center(line)
                clean = pickups.copy()
                x, y = player[:2]
                clean.paste(0, (x - 8, y - 8, x + 9, y + 9))
                role = 'trial' if kwargs.get('hazard_half_width') == 9 else 'release'
                keys = ([], ['ArrowLeft'], ['ArrowRight'], ['ArrowUp'], ['ArrowDown'])
                assert [keys[d] for d in directions] == target[role]['keys'] and role not in paths
                samples = footprint(player, obs, speed, directions, hazards, clean, agent)
                for sample in samples:
                    sample['distance_from_stripe'] = abs(sample['x'] - center)
                paths[role] = dict(
                    car=list(player),
                    center=center,
                    scroll=speed,
                    projected=samples,
                    clear_ticks=agent.side_clear_ticks(hazards, player, obs, speed, directions),
                )
            return directions

        with patch.object(agent, 'track_course', trace):
            replay = inspect(race, 'trial', replay_only=True, builds=builds)
        assert replay['matches'] == len(replay['choices']) == 599 and set(paths) == set(builds)
        for role in builds:
            paths[role]['observed'] = pictures(folder / (road + '-' + role), tick, agent)
        report[road] = dict(frame=tick, picture=target['picture'], verified_decisions=599, paths=paths)
    return report


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('originals', type=Path)
    cli.add_argument('players', type=Path)
    cli.add_argument('--check', action='store_true')
    args = cli.parse_args()
    report = measure(args.originals.resolve(), args.players.resolve())
    if args.check:
        assert report == read(HERE / 'paths.json')
    else:
        save(HERE / 'paths.json', report)
