"""Keep the original camera pictures used in the short film and verify the two players' visible readings."""
import argparse
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory

from score import CASES, HERE, read, unpack, write


FIRST_VISIT = list(range(828, 885, 8))
RETRY = list(range(2352, 2409, 4))
LAST_MOVES = [2440, 2472, 2508, 2596]
PHOTO_FRAMES = {'control_camera': FIRST_VISIT + RETRY, 'candidate': RETRY + LAST_MOVES}
CAMERA = {'control_camera': 'control-camera', 'candidate': 'trial'}
ARCHIVE = HERE/'pictures.tar.xz'


def distances(cells):
    """Count single-square walks on this picture, with flowers and pickups treated as passable."""
    if '@' not in cells:
        return None
    start = cells.index('@')
    lengths, queue = {start:0}, deque([start])
    while queue:
        at = queue.popleft()
        for i in (at-30,at+30,at-1,at+1):
            if 0 <= i < len(cells) and abs(i%30-at%30)<=1 and cells[i]!='#' and i not in lengths:
                lengths[i] = lengths[at]+1
                queue.append(i)
    return {name:min((lengths[i] for i,c in enumerate(cells) if c==symbol and i in lengths),default=None)
            for name,symbol in [('nearest_battery','b'),('stairs','>')]}


def pack(runs):
    included = set()
    with tarfile.open(ARCHIVE, 'w:xz', preset=2) as bundle:
        for case, frames in PHOTO_FRAMES.items():
            camera = runs/CAMERA[case]/'camera-pictures'
            for frame in frames:
                photo = camera/f'{frame:05d}.jpg'
                digest = sha256(photo.read_bytes()).hexdigest()
                if digest not in included:
                    bundle.add(photo, arcname=digest+'.jpg', recursive=False)
                    included.add(digest)


def measure(source):
    sys.path.insert(0, str(source.resolve()))
    from agent import dungeon_scene
    from dungeon_movement import pictured_hud
    evidence = {}
    with TemporaryDirectory() as tmp, tarfile.open(ARCHIVE) as pictures:
        for case, frames in PHOTO_FRAMES.items():
            root = Path(tmp)/case
            unpack(CASES[case][0], root)
            turns = {r['frame']: r for r in map(json.loads, (root/'turns.jsonl').read_text().splitlines())}
            readings = {}
            for frame in frames:
                row = turns[frame]
                digest = row['image_sha256']
                jpeg = pictures.extractfile(digest+'.jpg').read()
                assert sha256(jpeg).hexdigest() == digest
                cells, _ = dungeon_scene(jpeg)
                assert pictured_hud(jpeg) == row['hud']
                if row.get('maze_tiles'):
                    # The live reader can retain floor tiles hidden by a transient pickup caption.
                    for symbol in '@f':
                        assert [i for i,c in enumerate(cells) if c == symbol] == [
                            i for i,c in enumerate(row['maze_tiles']) if c == symbol]
                readings[str(frame)] = dict(seconds=row['seconds'], hud=row['hud'], key=row['key'],
                                            player=cells.index('@') if '@' in cells else None,
                                            flowers=[i for i,v in enumerate(cells) if v=='f'],
                                            walking_distances=distances(cells), sha256=digest)
            evidence[case] = readings
    fork = read(HERE/'fork.json')
    for row in fork['earlier']:
        earlier = evidence['control_camera'][str(row['frame'])]
        assert (earlier['sha256'], earlier['flowers']) == (row['sha256'], row['flowers'])
    assert evidence['candidate'][str(fork['frame'])]['sha256'] == fork['common_picture']
    for side, name in [('candidate', 'candidate_outcome'), ('control_camera', 'selected_outcome')]:
        observed = fork[name]
        assert evidence[side][str(observed['frame'])]['sha256'] == observed['sha256']
    return evidence


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--pack', type=Path, metavar='RUNS')
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    if args.pack:
        pack(args.pack)
    results = measure(args.source)
    if args.write:
        write(HERE/'pictures.json', results)
    else:
        assert results == read(HERE/'pictures.json')
    print(sum(map(len, results.values())), 'original game pictures matched the turn ledgers')
