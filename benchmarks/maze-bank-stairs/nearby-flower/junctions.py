"""Read the three original junction pictures and evaluate a built notebook's stairs rule."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile

HERE = Path(__file__).resolve().parent
STAIRS = HERE.parent
sys.path.insert(0, str(STAIRS.parent / 'maze-exits'))
from maze_pixels import read_picture

CASES = [
    ('October', STAIRS/'qualification/mac/october-trial.tar.xz',
     STAIRS/'qualification/mac/october-selected.tar.xz', 5376, 'fork'),
    ('April', STAIRS/'mac-april.tar.xz', STAIRS/'mac-april-last-charge.tar.xz', 9544, 'junction'),
    ('July', STAIRS/'july.tar.xz',
     STAIRS.parent/'maze-flower-on-battery-route/current-notebook/route-only/mac/2026-07-23-trial.tar.xz',
     8064, 'junction'),
]


def pictured_turn(path, frame, prefix):
    with tarfile.open(path) as archive:
        image = archive.extractfile(f'{prefix}-{frame}.jpg').read()
        row = next(r for r in map(json.loads, archive.extractfile('turns.jsonl')) if r['frame'] == frame)
    assert sha256(image).hexdigest() == row['image_sha256']
    return row, image


def pack_snapshots(directory):
    directory.mkdir(exist_ok=True, parents=True)
    for month, path, _, frame, prefix in CASES:
        row, image = pictured_turn(path, frame, prefix)
        with tarfile.open(directory/(month.lower()+'.tar'), 'x') as tape:
            for name, data in [('turns.json', json.dumps([row]).encode()), (row['image_sha256']+'.jpg', image)]:
                info = tarfile.TarInfo(name)
                info.size = len(data)
                tape.addfile(info, BytesIO(data))


def compare(agent, notebook):
    data = notebook.read_bytes()
    cell, = [c for c in json.loads(data)['cells'] if c['id'] == 'agent']
    assert ''.join(cell['source'][1:]) == Path(agent.__file__).read_text()
    results = {}
    for month, path, alternative, frame, prefix in CASES:
        row, image = pictured_turn(path, frame, prefix)
        board, hud = read_picture(BytesIO(image))
        digest = sha256(image).hexdigest()
        assert digest == row['image_sha256'] and board == row['maze_tiles'] and hud == row['hud']
        with tarfile.open(alternative) as archive:
            other = next(r for r in map(json.loads, archive.extractfile('turns.jsonl')) if r['frame'] == frame)
        assert other['image_sha256'] == digest and other['tool'] == 'press_key'
        key = other['params']['key']
        player, stairs = board.index('@'), board.index('>')
        walks, chance = agent.flower_intercept_board(tuple(
            2 if pos == stairs else int(tile == '#') for pos, tile in enumerate(board)))
        dest = next(pos for pos, move in walks[player] if move == key)
        result = agent.bank_adjacent_stairs(board, player, stairs, hud['battery'], key)
        neighbors = [pos for pos, _ in walks[dest] if board[pos] == 'f']
        results[month] = dict(frame=frame, jpeg=digest, charge=hud['battery'],
                              flowers_beside_destination=len(neighbors),
                              three_move_support=[round(chance(dest,pos,3),6) for pos in neighbors],
                              choice=result)
    return dict(notebook=sha256(data).hexdigest(), junctions=results)


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--pack-snapshots':
        pack_snapshots(Path(sys.argv[2]))
        sys.exit(0)
    parser = argparse.ArgumentParser(description=__doc__)
    for label in ('source', 'official', 'notebook'):
        parser.add_argument(label, type=Path)
    args = parser.parse_args()
    sys.path[:0] = [str(args.source.resolve()), str(args.official.resolve())]
    import agent
    print(json.dumps(compare(agent, args.notebook), indent=2))
