"""Try the timing rule on the twelve original road cameras while reproducing every released reply."""
import argparse
from hashlib import sha256
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / 'later-side-contact'
sys.path.insert(0, str(HERE.parent / 'visible-lookahead'))
from pair import inspect, read, save


def compare(cameras, players):
    sys.path[:0] = [str(players / 'trial'), str(players / 'kit')]
    import agent
    assert sha256(Path(agent.__file__).read_bytes()).hexdigest() == read(HERE / 'builds.json')['trial']['agent']
    evaluate = agent.retime_racing_turn
    first = read(PREVIOUS / 'first-choices.json')
    builds = read(PREVIOUS / 'builds.json')
    report = {}
    for group, roads in read(PREVIOUS / 'roads.json').items():
        for name in roads:
            events = []
            anchor = {}
            def trace(hazards, car, obs, speed, ordinary):
                plan = evaluate(hazards, car, obs, speed, ordinary)
                if plan != ordinary or obs.frame == first[name]['frame']:
                    before, after = (agent.side_clear_ticks(hazards, car, obs, speed, p) for p in (ordinary, plan))
                    row = dict(frame=obs.frame, picture=sha256(obs.image).hexdigest(), original=ordinary,
                               timed=plan, original_clear=before, timed_clear=after)
                    if obs.frame == first[name]['frame']:
                        assert row['picture'] == first[name]['drivers']['release']['picture']
                        anchor.update(row)
                    if plan != ordinary:
                        assert 0 <= before < after and len(plan) == len(ordinary)
                        assert [k for k in plan if k] == [k for k in ordinary if k]
                        events.append(row)
                return ordinary
            race = cameras / group / name / (name + '-release')
            receipt = read(race / 'practice.json')
            assert receipt['notebook_sha256'] == builds['release']['notebook']
            assert receipt['source_sha256'] == builds['release']['agent']
            with patch.object(agent, 'retime_racing_turn', trace):
                replay = inspect(race, 'release', replay_only=True, builds=builds)
            assert replay['matches'] == len(replay['choices']) == 599
            report[name] = dict(original_replies=replay['matches'], earlier_first_change=anchor, changes=events)
    return report


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('cameras', type=Path)
    cli.add_argument('players', type=Path)
    cli.add_argument('--check', action='store_true')
    args = cli.parse_args()
    results = compare(args.cameras.resolve(), args.players.resolve())
    path = HERE / 'original-turns.json'
    if args.check:
        assert results == read(path)
    else:
        save(path, results)
    for road, row in results.items():
        print(road, len(row['changes']), row['earlier_first_change'])
