"""Compare both route policies on original pictures, queued keys and measured car health."""
import argparse
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys
from unittest.mock import patch
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'pictured-car-center'))
from score_ink import recorded_plan


def compare(players, archives):
    sys.path[:0] = [str(players / 'reader'), str(players / 'kit')]
    import agent as reader
    spec = importlib.util.spec_from_file_location('refill_value_driver', players / 'trial' / 'agent.py')
    trial = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = trial
    spec.loader.exec_module(trial)
    builds = json.loads((HERE / 'builds.json').read_bytes())
    for role, module in (('reader', reader), ('trial', trial)):
        assert sha256(Path(module.__file__).read_bytes()).hexdigest() == builds[role]['agent']

    def evaluate(values):
        result = {}
        for name, agent in (('reader', reader), ('trial', trial)):
            program = agent.track_course(**values)
            with patch.object(agent, 'footprint_route', return_value=None):
                portable = agent.track_course(**values)
            assert list(program) == list(portable)
            no_refill = agent.track_course(**{**values, 'pickups': Image.new('L', values['pickups'].size)})
            result[name] = dict(program=program, without_refills=no_refill)
        assert result['reader']['without_refills'] == result['trial']['without_refills']
        return result

    reports = []
    for road, batch, wanted in (('e','e',(472,484)), ('f','f-repeat',())):
        race = archives / batch / (road + '-trial')
        for raw in (race / 'turns.jsonl').read_bytes().splitlines():
            turn = json.loads(raw)
            if wanted and turn['frame'] not in wanted:
                continue
            if not wanted:
                if turn['race_screen'] != 'racing':
                    continue
                jpeg = (race / 'pictures' / (turn['image_sha256'] + '.jpg')).read_bytes()
                colors = reader.race_colors(reader.track_image(jpeg))
                player = reader.track_player(colors.car, colors.filled)
                if player is None or player[2] > .5:
                    continue
            fact = dict(frame=turn['frame'], image=turn['image_sha256'], tool=turn['tool'], params=turn['params'])
            values, _ = recorded_plan(reader, race, fact)
            if not wanted and values['player'][2] > .5:
                continue
            data = evaluate(values)
            if not wanted:
                if data['reader']['program'] == data['reader']['without_refills']:
                    continue
                assert data['reader']['program'] == data['trial']['program']
            reports.append(dict(road=road, frame=turn['frame'], image=turn['image_sha256'],
                                health=values['player'][2], decisions=data))
            if not wanted:
                break
    assert len(reports) == 3
    return reports


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('players', type=Path)
    cli.add_argument('archives', type=Path)
    args = cli.parse_args()
    print(json.dumps(compare(args.players.resolve(), args.archives.resolve()), indent=2))
