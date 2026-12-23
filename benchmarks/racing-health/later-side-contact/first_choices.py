"""Read the first different steering program and count green and purple decision pictures."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'return-reserve'))
from t_assess import keys_at


def read(path):
    return json.loads(path.read_bytes())


def measure(root, players, study=HERE):
    sys.path[:0] = [str(players/'release'), str(players/'kit')]
    import agent
    from race_score import read_race_score, read_racing_line
    repeats = read(study/'repeats.json') if (study/'repeats.json').exists() else {}
    report = {}
    for group in ('primary','unseen'):
        group_data = read(study/(group+'.json'))
        for name, checked in group_data['roads'].items():
            path = group_data['comparisons'][name]
            tick = path['first_different_request']
            batch = group+'-repeat' if name in repeats.get(group,[]) else group
            row = report[name] = dict(frame=tick, drivers={})
            for role in ('release','trial'):
                race = root/batch/name/(name+'-'+role)
                turns = [json.loads(line) for line in (race/'turns.jsonl').read_bytes().splitlines()]
                states = Counter(t['race_line'] or 'unread' if t['race_screen']=='racing' else t['race_screen']
                                 for t in turns)
                assert sum(states.values()) == checked[role]['controls']
                data = row['drivers'][role] = dict(decision_pictures=dict(states))
                if tick is None:
                    continue
                turn = next(t for t in turns if t['frame']==tick)
                key = turn['image_sha256']
                assert path['picture_at_request'] == [key,key]
                jpeg = (race/'pictures'/(key+'.jpg')).read_bytes()
                assert sha256(jpeg).hexdigest() == key
                image = agent.track_image(jpeg)
                scene, score = read_race_score(image)
                assert (scene,score) == (turn['race_screen'],turn['race_score'])
                colors = agent.race_colors(image)
                car = agent.track_player(colors.car, colors.filled)
                data.update(picture=key,score=score,stripe=read_racing_line(image),
                            car=list(car) if car else None,keys=keys_at(race,tick))
    return report


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('players',type=Path)
    p.add_argument('--study', type=Path, default=HERE)
    p.add_argument('--check',action='store_true')
    args=p.parse_args()
    data=measure(args.root.resolve(),args.players.resolve(), args.study.resolve())
    if args.check:
        assert data==read(args.study/'first-choices.json')
    else:
        (args.study/'first-choices.json').write_text(json.dumps(data,indent=2)+'\n')
