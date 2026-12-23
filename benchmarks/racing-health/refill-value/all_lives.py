"""Count pictured points across completed lives and the final live score once."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

from study import COURSES, HERE, ROLES
from pair import read


def measure(root, players):
    sys.path[:0] = [str(players / 'release'), str(players / 'kit')]
    from agent import track_image
    from race_score import read_race_score

    scores = read(HERE / 'results.json')['roads']
    mac = read(HERE / 'mac-f.json')
    result = {}
    for batch in (*COURSES, 'mac-f'):
        name = 'f' if batch == 'mac-f' else batch
        result[batch] = {}
        for role in ROLES:
            race = root / batch / (name + '-' + role)
            endpoint = json.loads((race / 'turns.jsonl').read_bytes().splitlines()[-1])
            frame = endpoint['frame']
            key = endpoint['image_sha256']
            raw = (race / 'pictures' / (key+'.jpg')).read_bytes()
            assert sha256(raw).hexdigest() == key
            scene, value = read_race_score(track_image(raw))
            assert (scene, value) == (endpoint['race_screen'], endpoint['race_score'])
            row = mac[role]['mac'] if batch == 'mac-f' else scores[batch][role]
            cards = row['cards']
            assert len(cards) == row['crashes']
            if scene == 'racing' and value is not None:
                total = sum(cards) + value
            elif scene == 'menu' and cards and value == cards[-1]:
                total = sum(cards)
            else:
                total = None
            result[batch][role] = dict(completed=cards, final_frame=frame, final_image=key,
                                       final_scene=scene, final_score=value, all_lives=total)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('players', type=Path)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    data = measure(args.root, args.players)
    path = HERE / 'all-lives.json'
    if args.check:
        assert read(path) == data
    else:
        path.write_text(json.dumps(data, indent=2) + '\n')
