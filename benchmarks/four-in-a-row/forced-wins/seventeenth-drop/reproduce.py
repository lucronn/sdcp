"""Download both frozen notebooks and grade all 288 positions again."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json

from grade_earlier import compare
from verify import extracted

HERE = Path(__file__).resolve().parent


def reproduce():
    pins = json.loads((HERE / 'releases.json').read_bytes())
    recorded = json.loads((HERE / 'tactics.json').read_bytes())
    with TemporaryDirectory() as tmp:
        old, new = [extracted(Path(tmp), pins, k) for k in ('release', 'trial')]
        current = compare(old, new)
    for new, old in zip(current, recorded, strict=True):
        for key in ('seed','fresh','count','improved','worse','changed'):
            assert new[key] == old[key]
        for role in ('released','trial'):
            assert new[role]['optimal'] == old[role]['optimal'] == new['count']
    return {'positions': sum(row['count'] for row in current),
            'fresh': sum(row['count'] for row in current if row['fresh']),
            'previous_optimal': sum(row['released']['optimal'] for row in current),
            'revised_optimal': sum(row['trial']['optimal'] for row in current)}


if __name__ == '__main__':
    print(json.dumps(reproduce(), indent=2))
