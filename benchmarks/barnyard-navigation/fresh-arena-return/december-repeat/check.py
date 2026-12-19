"""Read the physical input receipts and locate the same crate in the public recording."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import tarfile

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ARENA = HERE.parents[1]
measurements = run_path(str(ARENA / 'two-way-return/verify.py'))
spectator = run_path(str(ARENA / 'sideways-jump/spectator.py'))


def verify():
    frames, pictures = spectator['read'](HERE / 'spectator.tar.xz')
    with tarfile.open(HERE / 'originals.tar.gz') as tape, tarfile.open(HERE.parent / 'fresh-round.tar.gz') as earlier:
        for name in ('guard.py', 'crate.py'):
            assert tape.extractfile(name).read() == earlier.extractfile(name).read()
        def read(name):
            return tape.extractfile('evidence/' + name).read()
        entry = json.loads(read('entry.json'))
        a, b = entry['before'], entry['after']
        assert entry['control'] == {'type': 'button', 'code': 'left'} and entry['down'] < entry['up']
        assert a['surface'] == b['surface'] and a['view'] == b['view'] and a['frame'] < b['frame']
        assert a['timestamp_ns'] < entry['input_start_ns'] < entry['input_end_ns'] < b['timestamp_ns']
        for r in [a, b]:
            pixels = Image.open(BytesIO(read(r['file']))).convert('RGBA').tobytes()
            assert sha256(pixels).hexdigest() == r['sha256']
        assert read('first-panel.png') == read('current.png') == read(a['file'])
        step = json.loads(read('first.json'))
        rows = step['rows']
        assert b['timestamp_ns'] < rows[0]['observed_ns']
        result = measurements['measure'](read, 'first')
        assert result['result'] == 'returned' and result['inputs'] == ['KeyD', 'KeyA']
        tracked = result.pop('separate_patches_moving_with_step')
        result['separate_patches_followed'] = len(tracked)
        grey = measurements['grey']
        left, top, w, h = step['bounds']
        box = left, top - 80, left + w, top - 80 + h
        public = {k: grey(Image.open(BytesIO(v)).crop(box)) for k, v in pictures.items()}
        reference = grey(Image.open(BytesIO(read(rows[0]['file']))))
        matched = []
        last = -1
        for row in rows:
            native = grey(Image.open(BytesIO(read(row['file']))))
            costs = {k: float(np.abs(native - img).mean()) for k, img in public.items()}
            index = min(range(last + 1, len(frames)), key=lambda i: costs[frames[i]['picture']])
            key = frames[index]['picture']
            error = costs[key]
            assert error < 3, (row['file'], error)
            x = measurements['controller_patch'](reference, public[key], *step['reference_top_left'])
            assert abs(x - row['x']) <= 2
            matched.append(dict(frame=index, x=x, mean_gray_error=round(error, 2)))
            last = index
        result['correction_ms_after_picture'] = round((rows[3]['input_start_ns'] - rows[2]['observed_ns']) / 1e6, 1)
        result['key_holds_ms'] = [round((r['input_end_ns'] - r['input_start_ns']) / 1e6, 1)
                                  for r in rows if 'key' in r]
    return dict(movement=result, viewer=dict(frames=len(frames), distinct=len(pictures),
                seconds=round((frames[-1]['ns'] - frames[0]['ns']) / 1e9, 2), samples=matched))


if __name__ == '__main__':
    print(json.dumps(verify(), indent=2))
