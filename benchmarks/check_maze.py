"""Check the public attempt ledger and its original peak pictures."""
import csv
import hashlib
from pathlib import Path


def main():
    folder = Path(__file__).resolve().parent
    with (folder/'maze-attempts.csv').open(newline='') as stream:
        rows = list(csv.DictReader(stream))
    for name in ('before', 'trial'):
        attempts = [r for r in rows if r['notebook'] == name]
        peaks, retry_peaks = [], []
        previous = None
        chain = True
        for ordinal, row in enumerate(attempts, 1):
            if ordinal != int(row['attempt']):
                raise ValueError(f'Attempt order disagrees in {name}')
            if previous is None:
                chain = row['origin'] == 'first_opening' and bool(row['opening_sha256'])
            else:
                frames = [previous['opening_frame'], previous['depletion_frame'], row['restart_issued_frame'],
                          row['restart_acknowledged_frame'], row['opening_frame']]
                linked = (row['origin'] == 'verified_restart' and previous['depletion_sha256']
                          and row['opening_sha256'] and all(frames))
                if linked:
                    start, depletion, issued, acknowledged, opening = map(int, frames)
                    linked = start <= depletion <= issued < acknowledged <= opening
                chain = chain and bool(linked)
            eligible = chain and ordinal >= 3
            if int(row['eligible_after_two_restarts']) != int(eligible):
                raise ValueError(f'Unverified restart chain in {name} attempt {ordinal}')
            if row['peak_score']:
                photo = folder/'maze-peaks'/(row['peak_sha256']+'.jpg')
                if hashlib.sha256(photo.read_bytes()).hexdigest() != row['peak_sha256']:
                    raise ValueError(f'Pictured peak disagrees in {name} attempt {ordinal}')
                score = int(row['peak_score'])
                peaks.append(score)
                if eligible:
                    retry_peaks.append(score)
            previous = row
        print(f'{name}: {len(attempts)} attempts, overall peak {max(peaks)}, '
              f'peak after two verified restarts {max(retry_peaks, default=None)}')


if __name__ == '__main__':
    main()
