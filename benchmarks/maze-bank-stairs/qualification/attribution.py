"""Locate the first difference between the predecessor and both first attempts."""
from hashlib import sha256
from io import BytesIO
import json

from check import HERE, forks, maze_run, next_room, pair, read_picture


def verify():
    losing = next((label for label in ('october', 'february')
                   if pair(label)['difference'] < 0), None)
    if losing is None:
        return {'losing_layout': None}
    date = pair(losing)['day']
    run, rows, files, job = maze_run(losing + '-predecessor', 'predecessor', date)
    for finished in (HERE / 'mac').glob('**/*.job.json'):
        previous = json.loads(finished.read_bytes())
        if previous['role'] != 'predecessor':
            assert previous['end_ns'] <= job['start_ns']
    comparisons = {}
    for suffix, role in [('selected', 'parent'), ('trial', 'candidate')]:
        other, turns, images, _ = maze_run(losing + '-' + suffix, role, date)
        assert other['seed'] == run['seed']
        assert other['opening_walls_sha256'] == run['opening_walls_sha256']
        change = forks(turns, rows)
        first = change['first_changed_reply_on_shared_picture']
        if first:
            frame = first['frame']
            digest = rows[frame]['image_sha256']
            assert digest == turns[frame]['image_sha256']
            first['jpeg_sha256'] = digest
            available = [picture for source in (files, images) for name, picture in source.items()
                         if name.endswith('.jpg') and sha256(picture).hexdigest() == digest]
            if role == 'candidate':
                assert sha256(files[f'fork-{frame}.jpg']).hexdigest() == digest
            if available:
                board, hud = read_picture(BytesIO(available[0]))
                assert board == rows[frame]['maze_tiles'] == turns[frame]['maze_tiles']
                assert hud == rows[frame]['hud'] == turns[frame]['hud']
                first['next_room'] = dict(compared=next_room(turns,images,frame),
                                          predecessor=next_room(rows,files,frame))
            first['original_picture_retained'] = bool(available)
        comparisons[role] = change
    return {'losing_layout': losing, 'date': date, 'predecessor': run, 'comparisons': comparisons}


if __name__ == '__main__':
    print(json.dumps(verify(), indent=2))
