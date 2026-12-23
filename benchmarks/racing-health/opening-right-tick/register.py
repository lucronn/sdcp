"""Read the opening reply and the four accepted keys from the selected driver's archive."""
import argparse
from pathlib import Path
import sys

from race import HERE, HEALTH, read, save
sys.path.insert(0, str(HEALTH/'return-reserve'))
from assess import parsed
from t_assess import keys_at


def register(original):
    practice = read(original/'practice.json')
    selected = read(HEALTH/'next-program-clearance/package.json')
    assert practice['notebook_sha256'] == selected['notebook']
    assert practice['source_sha256'] == selected['agent']
    assert practice['decision_grid']['unobserved_points'] == 0
    assert practice['practice_racing_layout']['seed'] == 669952
    frame = 96
    turn = next(t for t in parsed(original,'turns.jsonl') if t['frame'] == frame)
    original_keys = keys_at(original, frame)
    assert original_keys == [[], [], ['ArrowRight'], []]
    return dict(frame=frame, seconds=turn['seconds'], image=turn['image_sha256'],
                layout=practice['racing_opening']['layout_sha256'],
                action=[turn['tool'], turn['params']], original=original_keys,
                alternatives=dict(coast=[[], [], [], []], left=[[], [], ['ArrowLeft'], []]),
                first_possible_picture=frame+5+2)


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('original',type=Path)
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    measured=register(a.original)
    if a.check:
        assert measured==read(HERE/'choice.json')
    else:
        save(HERE/'choice.json',measured)
