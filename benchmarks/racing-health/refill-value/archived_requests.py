"""Replay the new entrant on the earlier refill reader's five recorded Linux request streams."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch
from study import HERE
from pair import inspect, read


def compare(players, archives):
    sys.path[:0] = [str(players / 'trial'), str(players / 'kit')]
    import agent
    builds = read(HERE / 'builds.json')
    assert sha256(Path(agent.__file__).read_bytes()).hexdigest() == builds['trial']['agent']
    reports = {}
    for road in ('e','f','o','p','stock'):
        race = archives / road / (road + '-trial')
        assert read(race / 'practice.json')['notebook_sha256'] == builds['reader']['notebook']
        health = {}
        course = agent.track_course

        def watch(line, hazards, pickups, player, obs, speed, **prices):
            health[obs.frame] = player[2]
            return course(line, hazards, pickups, player, obs, speed, **prices)

        with patch.object(agent, 'track_course', watch):
            replay = inspect(race, 'trial', replay_only=True, builds=builds)
        turns = [json.loads(line) for line in (race / 'turns.jsonl').read_bytes().splitlines()]
        changes = []
        for turn, tested in zip(turns, replay['choices'], strict=True):
            assert (turn['frame'], turn['image_sha256']) == (tested['frame'], tested['image'])
            if [turn['tool'], turn['params']] != tested['choice']:
                changes.append(dict(frame=turn['frame'], health=health.get(turn['frame'])))
        assert len(turns) - len(changes) == replay['matches']
        reports[road] = dict(controls=len(turns), measured_at_or_below_half=sum(h <= .5 for h in health.values()),
                             changed=len(changes), changes=changes)
    return reports


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('players', type=Path)
    cli.add_argument('archives', type=Path)
    args = cli.parse_args()
    print(json.dumps(compare(args.players.resolve(), args.archives.resolve()), indent=2))
