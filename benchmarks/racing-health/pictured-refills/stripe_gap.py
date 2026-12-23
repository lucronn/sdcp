"""Measure the time on the scoring stripe in both crash-free course comparisons."""
import argparse
from functools import lru_cache
from hashlib import sha256
from itertools import groupby
import json
from pathlib import Path
import sys


def timeline(race):
    frames = {}
    for line in (race / 'packets.jsonl').read_bytes().splitlines():
        packet = json.loads(line)
        for seconds, key in packet['frames']:
            frame = round(seconds * 20)
            assert frames.get(frame, key) == key
            frames[frame] = key
    return frames


def inspect(root, players):
    sys.path[:0] = [str(players / 'release'), str(players / 'kit')]
    from agent import track_image
    from race_score import read_race_score, read_racing_line
    result = {}
    for road in ('e', 'p'):
        races = {r: root / road / (road + '-' + r) for r in ('release', 'trial')}
        films = {r: timeline(path) for r, path in races.items()}
        assert films['release'].keys() == films['trial'].keys()

        @lru_cache(maxsize=128)
        def read(key):
            # Prefer either copy of the exact camera bytes.
            for folder in races.values():
                path = folder / 'pictures' / (key + '.jpg')
                if path.is_file():
                    raw = path.read_bytes()
                    assert sha256(raw).hexdigest() == key
                    board = track_image(raw)
                    scene, score = read_race_score(board)
                    return scene, score, read_racing_line(board) if scene == 'racing' else None
            raise FileNotFoundError(key)

        differences = []
        counts = {'release': 0, 'trial': 0}
        unclassified = 0
        for frame in sorted(films['release']):
            pair = {r: read(films[r][frame]) for r in races}
            if any(v[0] != 'racing' for v in pair.values()):
                continue
            if any(v[2] not in ('green', 'purple') for v in pair.values()):
                unclassified += 1
                continue
            for role, row in pair.items():
                counts[role] += int(row[2] == 'green')
            if pair['release'][2] == pair['trial'][2]:
                continue
            leader = 'release' if pair['release'][2] == 'green' else 'trial'
            differences.append((frame, leader))
        spans = []
        for (leader, _), group in groupby(enumerate(differences), key=lambda item: (item[1][1], item[1][0]-item[0])):
            ticks = [v[0] for _, v in group]
            first, last = ticks[0], ticks[-1]
            spans.append(dict(first=first, last=last, green=leader,
                              first_images={r: films[r][first] for r in races}))
        result[road] = dict(green_frames=counts, unclassified_in_both_racing=unclassified, different=spans)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('races', type=Path)
    parser.add_argument('players', type=Path)
    args = parser.parse_args()
    print(json.dumps(inspect(args.races.resolve(), args.players.resolve()), indent=2))
