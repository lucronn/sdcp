"""Recover the registration from the original participant camera and outgoing requests."""
import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def register(folder):
    receipt = json.loads((folder / 'practice.json').read_bytes())
    assert receipt['practice_racing_layout']['seed'] == 680443
    turns = {r['frame']: r for r in map(json.loads, (folder / 'turns.jsonl').read_bytes().splitlines())}
    assert len(turns) == 599
    cases = {}
    for life, normal in enumerate((888, 1804), start=1):
        for label, offset, count in (('early', -4, 1), ('double', 0, 2), ('triple', 0, 3)):
            frame = normal + offset
            t = turns[frame]
            action = [t['tool'], t['params']]
            original = 0 if offset else 1
            expected = ['skip', {}] if offset else ['sequence', {'steps': [
                {'keys': ['ArrowRight'], 'duration_frames': 1}, {'keys': [], 'duration_frames': 0}]}]
            assert action == expected
            cases[f'life{life}-{label}'] = dict(life=life, frame=frame, image=t['image_sha256'],
                action=action, original_right_ticks=original, right_ticks=count, overlap_frame=normal+8)
    return cases


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('original', type=Path)
    cli.add_argument('--check', action='store_true')
    args = cli.parse_args()
    data = register(args.original)
    path = HERE / 'choices.json'
    if args.check:
        assert json.loads(path.read_bytes()) == data
    else:
        path.write_text(json.dumps(data, indent=2) + '\n')
