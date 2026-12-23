"""Replay the first-contact notebook on 447 recorded decisions from the other public games."""
import argparse
from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
HEALTH = HERE.parent
sys.path.insert(0, str(HEALTH/'visible-lookahead'))
from pair import inspect, read, save
from stock_outcome import result

GAMES = ('blarglike', 'cavebots', 'asteroid_capitalist')


def measure(root, players, study=HERE):
    builds = read(study/'builds.json')
    ids = read(HEALTH/'next-program-clearance/builds.json')
    assert ids['trial'] == builds['release']
    sys.path[:0] = [str(players/'trial'), str(players/'kit')]
    import agent
    source = Path(agent.__file__).resolve()
    assert source == (players/'trial/agent.py').resolve()
    assert sha256(source.read_bytes()).hexdigest() == builds['trial']['agent']
    report = {}
    for game in GAMES:
        race = root/game/'players'/(game+'-trial')
        paths = sys.path.copy()
        try:
            original = result(race, players/'release', 'trial', game, builds=ids)
        finally:
            sys.path[:] = paths
        assert original['complete'] and len(original['frames']) == 596
        replay = inspect(race, 'trial', replay_only=True, builds=builds)
        changed = []
        for (frame, tool, params), choice in zip(original['controls'], replay['choices'], strict=True):
            assert frame == choice['frame'] and original['frames'][frame] == choice['image']
            if [tool, params] != choice['choice']:
                changed.append(frame)
        assert len(original['controls']) == 149 == replay['matches'] + len(changed)
        report[game] = dict(controls=149, pictures=596, matching=replay['matches'], differing_frames=changed,
                            original_score=original['score'])
    return dict(notebook=builds['trial']['notebook'], source=builds['trial']['agent'], games=report)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root', type=Path)
    p.add_argument('players', type=Path)
    p.add_argument('--study', type=Path, default=HERE)
    p.add_argument('--check', action='store_true')
    a = p.parse_args()
    data = measure(a.root.resolve(), a.players.resolve(), a.study.resolve())
    if a.check:
        assert data == read(a.study/'other-games.json')
    else:
        save(a.study/'other-games.json', data)
    print({name: r['matching'] for name,r in data['games'].items()})
