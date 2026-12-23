"""Replay the new participant on the two cameras that motivated the rule."""
import argparse
from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'visible-lookahead'))
from pair import inspect, read, save


def check(originals, players):
    sys.path[:0] = [str(players/'trial'), str(players/'kit')]
    import agent
    builds = read(HERE/'builds.json')
    assert sha256(Path(agent.__file__).read_bytes()).hexdigest() == builds['trial']['agent']
    source = HERE.parent/'later-up-or-right'
    programs = read(source/'choices.json')
    report = {}
    for road,(group,_) in read(source/'suite.json')['roads'].items():
        race = originals / group / road / (road+'-trial')
        assert read(race/'practice.json')['notebook_sha256'] == read(HERE.parent/'keep-turn-direction/builds.json')['trial']['notebook']
        target = programs[road]
        decisions = inspect(race, 'trial', replay_only=True, builds=builds)['choices']
        measured = next(r for r in decisions if r['frame'] == target['frame'])
        assert measured['image'] == target['picture']
        expected = 'release' if road == 'timing3' else 'trial'
        assert measured['choice'] == target[expected]['action']
        report[road] = dict(frame=measured['frame'],picture=measured['image'],matching_driver=expected,
                            applied_in_original=target[expected]['keys'],returned=measured['choice'])
    return report


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('originals', type=Path)
    cli.add_argument('players', type=Path)
    cli.add_argument('--check', action='store_true')
    args = cli.parse_args()
    result = check(args.originals.resolve(),args.players.resolve())
    if args.check:
        assert result == read(HERE/'registered-choices.json')
    else:
        save(HERE/'registered-choices.json',result)
    print({road:r['matching_driver'] for road,r in result.items()})
