"""Replay both frozen entrants on the twenty original released-driver camera and key histories."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
EARLIER = HERE.parent / 'turn-timing'
sys.path.insert(0, str(HERE.parent / 'visible-lookahead'))
from pair import inspect, read, save


def replay(root, players, role):
    sys.path[:0] = [str(players / role), str(players / 'kit')]
    import agent
    identity = read(HERE / 'builds.json')[role]
    assert sha256(Path(agent.__file__).read_bytes()).hexdigest() == identity['agent']
    assert sha256((players / (role + '.ipynb')).read_bytes()).hexdigest() == identity['notebook']
    original = read(EARLIER / 'builds.json')['release']
    result = {}
    for group, cases in read(EARLIER / 'courses.json').items():
        for name, seed in cases.items():
            race = root / group / name / (name + '-release')
            receipt = read(race / 'practice.json')
            assert (receipt['notebook_sha256'], receipt['source_sha256']) == (original['notebook'], original['agent'])
            checked = inspect(race, role, replay_only=True)
            turns = [json.loads(line) for line in (race / 'turns.jsonl').read_bytes().splitlines()]
            changed = []
            first = None
            for turn, action in zip(turns, checked['choices'], strict=True):
                assert action['frame'] == turn['frame'] and action['image'] == turn['image_sha256']
                actual = [turn['tool'], turn['params']]
                if action['choice'] != actual:
                    changed.append(turn['frame'])
                    if first is None:
                        first = dict(frame=turn['frame'], camera=action['image'], actual=actual, replay=action['choice'])
            assert len(turns) == 599 == checked['matches'] + len(changed)
            result[name] = dict(seed=seed, matching=checked['matches'], changed_frames=changed, first=first)
    return result


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('recordings', type=Path)
    cli.add_argument('players', type=Path)
    cli.add_argument('--role', choices=('release','trial'))
    cli.add_argument('--output', type=Path)
    cli.add_argument('--check', action='store_true')
    a = cli.parse_args()
    if a.role:
        save(a.output, replay(a.recordings.resolve(), a.players.resolve(), a.role))
    else:
        with TemporaryDirectory() as tmp:
            entries = {}
            for role in ('release', 'trial'):
                path = Path(tmp) / (role + '.json')
                subprocess.run([sys.executable, __file__, a.recordings, a.players, '--role', role, '--output', path], check=True)
                entries[role] = read(path)
        assert all(not row['changed_frames'] for row in entries['release'].values())
        result = dict(recorded=read(EARLIER / 'builds.json')['release']['notebook'], compared=read(HERE/'builds.json'),
                      original_controls=sum(r['matching'] for r in entries['release'].values()), candidate=entries['trial'])
        if a.check:
            assert result == read(HERE / 'previous-roads.json')
        else:
            save(HERE / 'previous-roads.json', result)
        print({k:len(r['changed_frames']) for k,r in result['candidate'].items()})
