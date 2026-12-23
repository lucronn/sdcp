"""Count which widened plans kept the original horizontal turn on the prior entrant's own cameras."""
import argparse
from hashlib import sha256
from itertools import groupby
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
HISTORY = HERE.parent/'later-side-contact'
sys.path.insert(0, str(HERE.parent/'visible-lookahead'))
from pair import inspect, read, save


def horizontal(plan):
    return [key for key, _group in groupby(key for key in plan if key in (1,2))]


def measure(cameras, players):
    sys.path[:0] = [str(players/'trial'), str(players/'kit')]
    import agent
    builds = read(HISTORY/'builds.json')
    assert sha256(Path(agent.__file__).read_bytes()).hexdigest() == builds['trial']['agent']
    count_clear = agent.side_clear_ticks
    output = {}
    for group, entries in read(HISTORY/'roads.json').items():
        for name in entries:
            calls = {}
            def trace(hazards, car, obs, speed, directions):
                clear = count_clear(hazards, car, obs, speed, directions)
                calls.setdefault(obs.frame, []).append((directions,clear,sha256(obs.image).hexdigest()))
                return clear
            race = cameras/group/name/(name+'-trial')
            receipt = read(race/'practice.json')
            assert receipt['notebook_sha256'] == builds['trial']['notebook']
            assert receipt['source_sha256'] == builds['trial']['agent']
            with patch.object(agent,'side_clear_ticks',trace):
                replay = inspect(race, 'trial', replay_only=True, builds=builds)
            assert replay['matches'] == len(replay['choices']) == 599
            accepted = []
            for frame, pair in calls.items():
                assert len(pair) in (1,2)
                if len(pair) == 1:
                    continue
                (ordinary, before, image), (wider, after, second_image) = pair
                assert 0 <= before < 4 and second_image == image
                if after <= before:
                    continue
                accepted.append(dict(frame=frame,picture=image,original=ordinary,wider=wider,original_clear=before,
                                     wider_clear=after,kept_horizontal_order=horizontal(ordinary)==horizontal(wider)))
            output[name] = dict(replies=replay['matches'], accepted=accepted)
    return output


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('cameras',type=Path)
    cli.add_argument('players',type=Path)
    cli.add_argument('--check',action='store_true')
    args = cli.parse_args()
    values = measure(args.cameras.resolve(), args.players.resolve())
    if args.check:
        assert values == read(HERE/'earlier-directions.json')
    else:
        save(HERE/'earlier-directions.json', values)
    for road, row in values.items():
        kept = sum(e['kept_horizontal_order'] for e in row['accepted'])
        print(road,kept,len(row['accepted']))
