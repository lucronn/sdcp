"""Compare first projected contact under both plans on the original wide driver's four histories."""
import argparse
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent/'racing-side-clearance'
sys.path.insert(0, str(HERE.parent/'opening-up-tick'))
from pictured_turn import footprint, inspect, read, save


def projections(cameras, players):
    sys.path[:0] = [str(players/'trial'), str(players/'kit')]
    import agent
    builds = read(PARENT/'builds.json')
    solver = agent.track_course
    report = {}
    for road in read(HERE/'roads.json')['primary']:
        events = {e['frame']: e for e in read(PARENT/('events-'+road+'.json'))['events']}
        measured = {}

        def trace(line, hazards, pickups, player, obs, speed, **kwargs):
            moves = solver(line, hazards, pickups, player, obs, speed, **kwargs)
            if obs.frame in events:
                wide = kwargs.get('hazard_half_width') == 9
                role = 'revised' if wide else 'original'
                assert list(moves) == events[obs.frame][role]
                path = footprint(player, obs, speed, moves, hazards, pickups, agent)
                first = next((i for i, p in enumerate(path) if p['side'] or p['normal']), len(path))
                ticks = -1 if any(p['normal'] for p in path) else first
                measured.setdefault(obs.frame, {})[role] = ticks
            return moves

        with patch.object(agent, 'track_course', trace):
            replay = inspect(cameras/road/(road+'-trial'), 'trial', replay_only=True, builds=builds)
        assert replay['matches'] == len(replay['choices']) == 599 and set(measured) == set(events)
        report[road] = {'controls': replay['matches'], 'events': {str(f): r for f, r in measured.items()},
                        'postponed': sum(r['revised'] > r['original'] for r in measured.values())}
    return report


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('cameras', type=Path)
    p.add_argument('players', type=Path)
    p.add_argument('--check', action='store_true')
    a = p.parse_args()
    data = projections(a.cameras, a.players)
    if a.check:
        assert data == read(HERE/'historical-projections.json')
    else:
        save(HERE/'historical-projections.json', data)
