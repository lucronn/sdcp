"""Check the first actual control divergence and the original scoring-stripe window."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from study import COURSES, HERE, ROLES
from pair import read


def turns(folder):
    return {row['frame']: row for row in map(json.loads, (folder / 'turns.jsonl').read_bytes().splitlines())}


def first_difference(a, b):
    ticks = sorted(a.keys() | b.keys())
    for index, tick in enumerate(ticks):
        left, right = a.get(tick), b.get(tick)
        if left and right and (left['tool'], left['params']) == (right['tool'], right['params']):
            continue
        def choice(row):
            return dict(tool=row['tool'], params=row['params'], image=row['image_sha256']) if row else None
        return dict(matched=index, frame=tick, same_picture=bool(left and right and left['image_sha256']==right['image_sha256']),
                    original=choice(left), revised=choice(right))
    return dict(matched=len(ticks), frame=None)


def examine(root, players):
    sys.path[:0] = [str(players / 'release'), str(players / 'kit')]
    from agent import track_image
    from race_score import read_race_score, read_racing_line

    comparisons, window = {}, {}
    for road in COURSES:
        captured = {role: turns(root / road / (road + '-' + role)) for role in ROLES}
        comparisons[road] = {role: first_difference(captured[role], captured['trial']) for role in ('release','reader')}
    for role in ROLES:
        folder = root / 'e' / ('e-' + role)
        samples = []
        for line in (folder / 'packets.jsonl').read_bytes().splitlines():
            for seconds, key in json.loads(line)['frames']:
                frame = round(seconds*20)
                if not 484 <= frame <= 502:
                    continue
                jpeg = (folder / 'pictures' / (key + '.jpg')).read_bytes()
                assert sha256(jpeg).hexdigest() == key
                board = track_image(jpeg)
                scene, points = read_race_score(board)
                color = read_racing_line(board) if scene == 'racing' else None
                samples.append(dict(frame=frame, scene=scene, points=points, stripe=color, image=key))
        window[role] = samples
    return dict(first_control=comparisons, native_e_window=window)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('players', type=Path)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    result = examine(args.root, args.players)
    dest = HERE / 'steering.json'
    if args.check:
        assert read(dest) == result
    else:
        dest.write_text(json.dumps(result, indent=2) + '\n')
