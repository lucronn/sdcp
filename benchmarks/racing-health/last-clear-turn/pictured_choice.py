"""Hold the camera and pending controls fixed and change only the available blue pickup pixels."""
import argparse
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys
from unittest.mock import patch
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'pictured-car-center'))
from score_ink import recorded_plan


def substitutions(root, players):
    sys.path[:0] = [str(players/'release'),str(players/'kit')]
    import agent
    spec = importlib.util.spec_from_file_location('trial_racer',players/'trial'/'agent.py')
    trial = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = trial
    spec.loader.exec_module(trial)
    ids = json.loads((HERE/'builds.json').read_bytes())
    for role, module in (('release',agent),('trial',trial)):
        assert sha256(Path(module.__file__).read_bytes()).hexdigest()==ids[role]['agent']

    rows = []
    for road, ticks in (('s',(276,280,284,288)),('f',(124,))):
        race=root/road/(road+'-trial')
        turns={r['frame']:r for r in map(json.loads,(race/'turns.jsonl').read_bytes().splitlines())}
        for tick in ticks:
            turn=turns[tick]
            fact=dict(frame=tick,tool=turn['tool'],params=turn['params'],image=turn['image_sha256'])
            opts,_ = recorded_plan(agent,race,fact)
            previous = opts['pickups']
            newer = trial.reachable_race_refills(previous,opts['line'],opts['player'])
            only = Image.new('L',previous.size)
            # The visible square that scrolls past x=187 on the archived road S.
            right = [box for box in agent.component_boxes(previous) if box[0]==187 and box[2]-box[0]>=6 and box[3]-box[1]>=6]
            if road=='s':
                box, = right
                only.paste(previous.crop(box),box[:2])
            removed = previous.copy()
            if road=='s':
                removed.paste(0,box)
            result = dict(road=road,frame=tick,image=fact['image'],car=list(opts['player']),
                          stripe=agent.scoring_stripe_center(opts['line']),square=right[0] if road=='s' else None,
                          original=agent.track_course(**opts),
                          revised=trial.track_course(**{**opts,'pickups':newer}),
                          without_square=agent.track_course(**{**opts,'pickups':removed}),
                          only_square=agent.track_course(**{**opts,'pickups':only}) if road=='s' else None,
                          empty=agent.track_course(**{**opts,'pickups':Image.new('L',previous.size)}))
            for module, field, expected in ((agent,previous,result['original']),(trial,newer,result['revised'])):
                with patch.object(module,'footprint_route',return_value=None):
                    assert module.track_course(**{**opts,'pickups':field})==expected
            rows.append(result)
    return rows


if __name__ == '__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('races',type=Path)
    cli.add_argument('players',type=Path)
    cli.add_argument('--check',action='store_true')
    a=cli.parse_args()
    data=substitutions(a.races.resolve(),a.players.resolve())
    path=HERE/'pictured-choice.json'
    if a.check:
        assert json.loads(json.dumps(data)) == json.loads(path.read_bytes())
    else:
        path.write_text(json.dumps(data,indent=2)+'\n')
    for r in data:
        print(r['road'],r['frame'],r['original'],r['revised'])
