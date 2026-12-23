"""Test which pictured refill sent the trial off the scoring stripe on road E."""
import argparse
import json
from pathlib import Path
import sys

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'pictured-car-center'))
from score_ink import recorded_plan


def inspect(root, players):
    sys.path[:0] = [str(players / 'trial'), str(players / 'kit')]
    import agent

    race = root / 'e' / 'e-trial'
    turns = {t['frame']: t for t in map(json.loads, (race / 'turns.jsonl').read_bytes().splitlines())}
    result = []
    for tick in (472, 484):
        turn = turns[tick]
        fact = dict(frame=tick, image=turn['image_sha256'], tool=turn['tool'], params=turn['params'])
        values, _ = recorded_plan(agent, race, fact)
        mask = values['pickups']
        choices = []
        for box in agent.component_boxes(mask):
            left, top, right, bottom = box
            if not (4 <= right-left <= 12 and 4 <= bottom-top <= 12):
                continue
            without = mask.copy()
            without.paste(0, box)
            only = Image.new('L', mask.size)
            only.paste(mask.crop(box), box[:2])
            choices.append(dict(box=box, without=agent.track_course(**{**values, 'pickups': without}),
                                only=agent.track_course(**{**values, 'pickups': only})))
        result.append(dict(frame=tick, source=turn['image_sha256'], health=values['player'][2],
                           observed=agent.track_course(**values),
                           no_pickups=agent.track_course(**{**values, 'pickups': Image.new('L', mask.size)}),
                           square_checks=choices))
    return result


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('races', type=Path)
    cli.add_argument('players', type=Path)
    args = cli.parse_args()
    print(json.dumps(inspect(args.races.resolve(), args.players.resolve()), indent=2))
