"""Compare the two actual camera streams and the native control records."""
import argparse
import json
from pathlib import Path


def read_lines(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def contestant(root, road, role, build):
    race = root / road / f'{road}-{role}'
    audit = json.loads((race.parent / f'{role}-audit.json').read_bytes())
    assert audit['complete'] and audit['book'] == build['notebook']
    assert audit['turns'] == audit['matched'] == 599 and audit['camera_frames'] == 2396
    assert audit['raw'] is None and audit['saved'] == 0
    turns = read_lines(race / 'turns.jsonl')
    inputs = {t['frame']: [t['tool'], t['params']] for t in turns}
    images = {}
    for packet, turn in zip(read_lines(race / 'packets.jsonl'), turns, strict=True):
        assert packet['image'] == turn['image_sha256'] and packet['frame'] == turn['frame']
        for time, image in packet['frames']:
            tick = round(time * turn['fps'])
            assert tick not in images or images[tick] == image
            images[tick] = image
    assert sorted(images) == list(range(1, 2397)) and sorted(inputs) == list(range(4, 2400, 4))
    card = next((t for t in turns if audit['crash_frames'] and t['frame'] >= audit['crash_frames'][0]
                 and t['race_screen'] == 'menu'), None)
    assert bool(audit['crash_frames']) == (card is not None)
    measured = {key: audit[key] for key in ('crashes', 'crash_frames', 'printed_scores', 'hud_best',
                'final', 'turns', 'matched', 'camera_frames', 'book', 'layout', 'raw', 'saved')}
    measured['best_life'] = max(n for n in [audit['hud_best'], audit['final'], *audit['printed_scores']] if n is not None)
    measured['first_result_decision'] = {k: card[k] for k in ('frame', 'race_score', 'image_sha256')} if card else None
    return measured, inputs, images


def compare(root, known, builds):
    result = {}
    for road, seed in known.items():
        old, old_keys, old_frames = contestant(root, road, 'release', builds['release'])
        new, new_keys, new_frames = contestant(root, road, 'trial', builds['trial'])
        assert old['layout'] == new['layout']
        result_frame = old['first_result_decision']['frame'] if old['first_result_decision'] else max(old_frames)
        assert old['first_result_decision'] == new['first_result_decision']
        first_key = next((f for f in old_keys if old_keys[f] != new_keys[f]), None)
        first_image = next((f for f in sorted(old_frames) if old_frames[f] != new_frames[f]), None)
        assert first_key is None or first_key > result_frame
        assert first_image is None or first_image > result_frame
        result[road] = dict(seed=seed, release=old, trial=new, first_different_control=first_key,
                            first_different_image=first_image, identical_through_result_frames=result_frame,
                            identical_through_result_decisions=sum(f <= result_frame for f in old_keys))
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path, help='directory containing both paired recordings and their replay audits')
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    here = Path(__file__).resolve().parent
    courses = json.loads((here / 'courses.json').read_bytes())['primary']
    builds = json.loads((here / 'builds.json').read_bytes())
    rows = compare(args.root, courses, builds)
    args.output.write_text(json.dumps(rows, indent=2) + '\n')
