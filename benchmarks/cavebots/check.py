"""Check the Cavebots dig ledger and the matched situation in the public replay."""
from collections import Counter
import csv
from hashlib import sha256
from pathlib import Path


def check_warnings(ledger):
    folder = Path(__file__).with_name('warnings')
    with (folder/'warnings.csv').open() as stream:
        events = list(csv.DictReader(stream))
    with (folder/'receipts.csv').open() as stream:
        receipts = {(r['host'],int(r['frame'])):r for r in csv.DictReader(stream)}
    digs = {int(r['click_frame']):r for r in ledger if r['notebook']=='warning reader'}
    counts = Counter()
    seen = set()
    for event in events:
        host = event['host']
        start, first, second, end = (int(event[k]) for k in
                                     ('click_frame','warning_frame','second_warning_frame','next_control_frame'))
        assert (host,start) not in seen
        seen.add((host,start))
        assert start < first < second < end and second-first == 4
        row = receipts[host,start]
        assert (row['tool'],row['picture_sha256']) == ('click',event['click_sha256'])
        assert int(receipts[host,start+4]['previous_run_frame']) == int(event['applied_frame'])
        for frame in range(start+4,end+1,4):
            row = receipts[host,frame]
            assert row['previous_tool'] == receipts[host,frame-4]['tool']
            assert row['previous_ok'] == '1' and not row['previous_error']
            assert frame-4 < int(row['previous_run_frame']) <= int(row['previous_received_frame']) <= int(row['previous_frame']) == frame
            assert (row['tool'] == 'skip') == (frame < end)
        assert receipts[host,first]['picture_sha256'] == event['warning_sha256']
        assert receipts[host,second]['picture_sha256'] == event['second_warning_sha256']
        assert event['picture'] == f'{host}-{start}.png'
        assert sha256((folder/event['picture']).read_bytes()).hexdigest() == event['picture_sha256']
        if host == 'mac':
            dig = digs[start]
            for key in ('tile_x','tile_y','click_sha256','applied_frame'):
                assert dig[key] == event[key]
            assert dig['outcome'] == event['original_outcome']
        counts[host,event['original_outcome']] += 1
    assert counts == {('mac','unverified'):9, ('mac','unchanged'):1, ('linux','unverified'):2}
    print('Pictured rejections among previously unverified clicks: 9 on Mac and 2 on Linux')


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
    check_warnings(ledger)


if __name__ == '__main__':
    main()
