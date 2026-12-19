"""Recheck the physical controls and the motion visible in native game crops."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import sys
import tarfile

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'sideways-jump'))
from patch_motion import follow, grey
from spectator import read as public_frames

previous = run_path(str(HERE.parent / "two-way-return" / "verify.py"))



def check(archive):
    with tarfile.open(archive, 'r:gz') as tape:
        def read(name):
            return tape.extractfile('evidence/' + name).read()

        def picture(name):
            return Image.open(BytesIO(read(name))).convert('RGB')

        entry = json.loads(read('entry.json'))
        assert entry['control'] == {'type': 'button', 'code': 'left'} and entry['down'] < entry['up']
        first, last = entry['before'], entry['after']
        assert first['surface'] == last['surface'] and first['frame'] < last['frame']
        assert first['timestamp_ns'] < entry['input_start_ns'] < entry['input_end_ns'] < last['timestamp_ns']
        for r in (first, last):
            assert sha256(picture(r['file']).convert('RGBA').tobytes()).hexdigest() == r['sha256']

        step = json.loads(read('fresh-left.json'))
        rows = step['rows']
        assert rows and rows[0]['observed_ns'] > last['timestamp_ns']
        inputs = []
        for a, b in zip(rows, rows[1:]):
            assert a['observed_ns'] < b['observed_ns'] and a['frame'] < b['frame']
            if 'key' in b:
                assert b['key'] in ('KeyA', 'KeyD') and b['down'] < b['up']
                assert a['observed_ns'] < b['input_start_ns'] < b['input_end_ns'] < b['observed_ns']
                inputs.append(b['key'])
        step_summary = {
            'result': step['result'], 'keys': inputs, 'positions': [r['x'] for r in rows],
            'seconds': round((rows[-1]['observed_ns'] - rows[0]['observed_ns']) / 1e9, 2),
        }
        patches = previous['measure'](read, 'fresh-left')
        step_summary['other_patches_tracked'] = len(patches['separate_patches_moving_with_step'])
        step_summary['other_patches_within_two_pixels'] = patches.get('separate_patches_back_within_two_pixels')
        viewer, photos = public_frames(HERE / 'spectator.tar.xz')
        left, top, width, height = step['bounds']
        top -= 80  # The spectator archive contains the game at desktop y=80.
        crop = left, top, left + width, top + height
        public = {k: grey(Image.open(BytesIO(jpg)).crop(crop)) for k, jpg in photos.items()}
        native = [grey(picture(r['file'])) for r in rows]
        matches = []
        for im in native:
            differences = {k: float(np.abs(pixels - im).mean()) for k, pixels in public.items()}
            i = min(range(len(viewer)), key=lambda n: differences[viewer[n]['picture']])
            row = viewer[i]
            error = differences[row['picture']]
            assert error < 3
            position = previous['controller_patch'](native[0], public[row['picture']], *step['reference_top_left'])
            matches.append({'index': i, 'seq': row['seq'], 'position': position, 'mean_gray_error': round(error, 2)})
        assert all(a['index'] < b['index'] for a, b in zip(matches, matches[1:]))
        assert all(abs(m['position'] - r['x']) <= 2 for m,r in zip(matches, rows, strict=True))
        step_summary['viewer'] = {
            'frames': len(viewer), 'different_game_pictures': len(photos),
            'seconds': round((viewer[-1]['ns'] - viewer[0]['ns']) / 1e9, 2),
            'closest_crops_in_order': matches,
        }
        jump = json.loads(read('sideways.json'))
        result = {'step': step_summary, 'jump': {'result': jump['result']}}
        if jump['result'] != 'finished':
            return result
        marks = jump['rows']
        down, space, right = [jump[k] for k in ('down', 'space_up', 'right_up')]
        assert jump['keys_down'] == [{'type': 'key', 'code': k, 'state': 'down'} for k in ('KeyD','Space')]
        assert space['event'] == {'type': 'key', 'code': 'Space', 'state': 'up'}
        assert right['event'] == {'type': 'key', 'code': 'KeyD', 'state': 'up'}
        assert down['seq'] < space['seq'] < right['seq'] < jump['release']['seq']
        assert rows[-1]['observed_ns'] < marks[0]['ns'] < marks[1]['ns'] < int(down['start_ns'])
        assert int(down['end_ns']) < int(space['end_ns']) < int(right['end_ns']) < marks[2]['ns']
        assert all(a['ns'] < b['ns'] and a['frame'] < b['frame'] for a,b in zip(marks,marks[1:]))
        left, top, w, h = jump['bounds']
        images, cursors = [], []
        for r in marks:
            im = picture(r['file'])
            assert im.size == (w,h) and sha256(im.tobytes()).hexdigest() == r['rgb_sha256']
            images.append(im)
            cursors.append([r['cursor'][0]-left, r['cursor'][1]-top])
        candidates = follow(images,cursors)
        tracked = {}
        for key, offsets in candidates.items():
            if any(d is None for d in offsets) or offsets[0] != [0,0] or max(map(abs, offsets[1])) > 2:
                continue
            peak = max(offsets[2:], key=lambda d:d[1])
            if peak[1] >= 3 and peak[0] <= -3 and abs(offsets[-1][1]) <= 2 and offsets[-1][0] <= -3:
                tracked[key] = {'highest':peak,'last':offsets[-1]}
        result['jump'].update({
            'pictures': len(marks), 'space_ms': round((int(space['end_ns'])-int(down['end_ns']))/1e6,1),
            'right_ms': round((int(right['end_ns'])-int(down['end_ns']))/1e6,1),
            'patches_tested': len(candidates), 'visible_sideways_landings': tracked,
        })
        return result

if __name__=='__main__':
    print(json.dumps(check(HERE/'fresh-round.tar.gz'), indent=2))
