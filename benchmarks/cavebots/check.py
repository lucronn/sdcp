"""Check the Cavebots dig ledger and the matched situation in the public replay."""
from collections import Counter
import csv
from pathlib import Path


def main():
    with Path(__file__).with_name('dig-attempts.csv').open() as stream:
        ledger = list(csv.DictReader(stream))
    totals = {'previous': (104, 13, 62, 26, 1), 'warning reader': (115, 36, 8, 66, 0)}
    assert {r['notebook'] for r in ledger} == set(totals)
    opening = {}
    for notebook, expected in totals.items():
        rows = [r for r in ledger if r['notebook'] == notebook]
        frames = [int(r['click_frame']) for r in rows]
        assert frames == sorted(set(frames))
        counts = Counter(r['outcome'] for r in rows)
        assert (len(rows), counts['excavated'], sum(int(r['failed_repeat']) for r in rows),
                counts['unverified'], counts['pending']) == expected
        for r in rows:
            if int(r['failed_repeat']):
                assert r['outcome'] == 'unchanged'
            if r['outcome'] == 'excavated':
                assert int(r['click_frame']) <= int(r['applied_frame']) < int(r['confirmation_frame'])
                assert int(r['stone_before']) < int(r['stone_after']) == int(r['stone_recheck'])
                assert len({r[k] for k in ('click_sha256','changed_sha256','recheck_sha256')}) == 3
        index = frames.index(2016)
        start, dig = rows[index:index+2]
        opening[notebook] = (start['click_sha256'],start['tile_x'],start['tile_y'])
        assert (dig['tile_x'],dig['tile_y'],dig['stone_before'],dig['stone_recheck']) == ('300','444','15','16')
        delay = (int(dig['click_frame'])-int(start['click_frame']))/20
        assert delay == (7.2 if notebook == 'previous' else 1.2)
        print(f"{notebook}: {counts['excavated']} verified digs; next dig in {delay} seconds")
    assert opening['previous'] == opening['warning reader']


if __name__ == '__main__':
    main()
