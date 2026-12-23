"""Find the next different choice after giving both racers the same opening press."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'return-reserve'))
from assess import parsed
from t_assess import keys_at


def measure(root):
    report = json.loads((HERE / 'results.json').read_bytes())
    repeats = json.loads((HERE / 'repeats.json').read_bytes())
    assert report['conclusions']['timing3']['eligible']

    def case(mode):
        name = 'timing3-' + mode
        return ('repeat/' if name in repeats else 'first/') + name

    passages = {}
    for driver, other in [('release','trial'), ('trial','release')]:
        crossing = report['attempts'][case('exchange')][driver]['comparison'][other]
        tick = crossing['first_different_request']
        assert tick > 56 and crossing['matched_prior_pictures'] >= tick
        programs = {}
        for role, mode in [(driver,'exchange'), (other,'control')]:
            path = root / case(mode)
            race = path / (path.name + '-' + role)
            turn = next(t for t in parsed(race,'turns.jsonl') if t['frame'] == tick)
            picture = turn['image_sha256']
            assert crossing['picture_at_request'] == [picture, picture]
            assert sha256((race/'pictures'/(picture+'.jpg')).read_bytes()).hexdigest() == picture
            programs[role] = keys_at(race, tick)
            assert programs[role] is not None
        assert programs['release'] != programs['trial']
        passages[driver] = dict(frame=tick, picture=picture, applied=programs,
                                first_different_picture=crossing['first_different_picture'])
    return passages


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('recordings', type=Path)
    cli.add_argument('--check', action='store_true')
    args = cli.parse_args()
    found = measure(args.recordings.resolve())
    path = HERE / 'later-turn.json'
    if args.check:
        assert found == json.loads(path.read_bytes())
    else:
        path.write_text(json.dumps(found, indent=2) + '\n')
    print(found)
