"""Read the green player and the 50-pixel lane spacing from the original camera."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

import numpy as np
from PIL import Image


def location(data):
    with Image.open(BytesIO(data)) as camera:
        rgb = np.asarray(camera.convert('RGB'))[::3, ::3].astype(np.int16)
    green = (rgb[:, :, 1] - rgb[:, :, 0] > 95) & (rgb[:, :, 1] - rgb[:, :, 2] > 95)
    ys, xs = np.nonzero(green)
    if len(xs) < 32:
        return None
    if np.ptp(ys) * 3 > 52 or np.ptp(xs) * 3 > 52:
        return None
    return float(np.mean(xs) * 3), float(np.mean(ys) * 3)


def score(root, notebook):
    practice = json.loads((root / 'practice.json').read_bytes())
    official, = json.loads((root / 'gga_run_details.json').read_bytes())['per_game_results']
    turns = [json.loads(line) for line in (root / 'turns.jsonl').read_bytes().splitlines()]
    packets = json.loads((root / 'pictures.json').read_bytes())
    assert practice['notebook_sha256'] == notebook and official['steps'] == len(turns)
    assert practice['seed'] == official['seed'] and not {'title', 'game_id', 'genre'} & packets[0]['info'].keys()
    observed = {}
    timestamps = {}
    decisions = []
    acknowledgments = 0
    for packet, turn in zip(packets, turns, strict=True):
        frame = packet['frame']
        assert frame == turn['frame'] and packet['image'] == turn['image_sha256'] == packet['recent'][-1][1]
        decisions.append(frame)
        if len(decisions) > 1:
            ack = turn['previous']
            previous = turns[len(decisions)-2]
            if ack.get('ok') and ack['tool'] == previous['tool'] and not ack.get('notice') and not ack.get('error'):
                acknowledgments += 1
        for seconds, key in packet['recent']:
            tick = round(seconds * 20)
            assert tick not in timestamps
            timestamps[tick] = key
            if key not in observed:
                pixels = (root / 'pictures' / (key + '.jpg')).read_bytes()
                assert sha256(pixels).hexdigest() == key
                observed[key] = location(pixels)
    assert len(set(decisions)) == len(decisions) and decisions == sorted(decisions)
    first = observed[timestamps[min(timestamps)]]
    assert first and abs(first[1] - 475) < 4
    maximum = -1
    current = None
    previous_tick = None
    connected = False
    finished = False
    crossings = []
    advances = []
    returns = []
    unreadable = 0
    for tick, key in sorted(timestamps.items()):
        point = observed[key]
        if point is None:
            unreadable += 1
            connected = False
            current = None
            continue
        row = round((first[1] - point[1]) / 50)
        assert abs(first[1] - point[1] - row * 50) < 5 and 0 <= row <= 9
        if previous_tick != tick - 1 or (current is not None and abs(current - row) > 1):
            connected = False
        if row == 0:
            if current is not None and current > 0:
                returns.append({'frame': tick, 'from_row': current, 'jpeg': key})
            connected = True
            finished = False
        if row > maximum:
            maximum = row
            advances.append({'row': row, 'frame': tick, 'seconds': tick / 20, 'jpeg': key})
        if row == 9 and connected and not finished:
            crossings.append({'seconds': tick / 20, 'frame': tick, 'jpeg': key})
            finished = True
        previous_tick, current = tick, row
    cadence = official['cadence_stats']
    render = official['render_stats']
    missing_turns = sorted(set(range(4,600,4)) - set(decisions))
    clean = (official['status'] == 'ok' and render['game_s'] == 30 and not render['wall_capped_s']
             and not render['input_timeouts'] and official['picture_stats']['drawn'] == 600
             and not missing_turns and len(turns) == cadence['replies'] == 149 and acknowledgments == 148
             and not any(cadence[k] for k in ('refused','dropped','reloads','relaunches'))
             and not any(practice[k] for k in ('agent_errors','refused','dropped')) and not official['action_errors'])
    return {'notebook': notebook, 'seed': practice['seed'], 'opening': timestamps[min(timestamps)], 'clean': clean,
            'turns': len(turns), 'expected_turns': 149, 'frames_drawn': official['picture_stats']['drawn'],
            'delivered_pictures': len(timestamps), 'missing_turns': missing_turns,
            'previous_actions_acknowledged': acknowledgments, 'action_errors': official['action_errors'],
            'refused': practice['refused'], 'dropped': practice['dropped'], 'callback_errors': practice['agent_errors'],
            'unreadable_pictures': unreadable, 'maximum_rows_forward': maximum, 'crossings': crossings,
            'first_picture_at_each_new_row': advances, 'returns_to_start': returns,
            'tools': dict(Counter(t['tool'] for t in turns))}


if __name__ == '__main__':
    args = ArgumentParser(description=__doc__)
    args.add_argument('run', type=Path)
    args.add_argument('notebook')
    a = args.parse_args()
    print(json.dumps(score(a.run,a.notebook), indent=2))
