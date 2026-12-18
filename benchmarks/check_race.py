"""Recalculate the published paired-frame results with Python 3."""
import csv
from pathlib import Path
from statistics import median


def main():
    lanes = ('screenshot', 'measurements')
    pairs = {}
    with Path(__file__).with_name('matched-turns.csv').open(newline='') as stream:
        for row in csv.DictReader(stream):
            frame = int(row['frame'])
            pair = pairs.setdefault(frame, {})
            lane = row['lane']
            if lane not in lanes or lane in pair:
                raise ValueError(f'Unexpected or duplicate lane at frame {frame}')
            pair[lane] = row

    for frame, pair in pairs.items():
        if set(pair) != set(lanes):
            raise ValueError(f'Unpaired frame {frame}')
        first, second = (pair[lane] for lane in lanes)
        for field in ('photo', 'model', 'common_prompt_bytes'):
            if first[field] != second[field]:
                raise ValueError(f'Mismatched {field} at frame {frame}')

    byte_counts = {}
    for lane in lanes:
        rows = [pair[lane] for pair in pairs.values()]
        seconds = median(float(row['dispatch_ms']) for row in rows) / 1000
        legal = sum(int(row['legal']) for row in rows)
        byte_counts[lane] = sum(int(row['observation_bytes']) for row in rows)
        print(f'{lane}: {seconds:.2f} s median, {byte_counts[lane]:,} observation bytes, '
              f'{legal}/{len(rows)} legal replies')
    gains = [float(pair['screenshot']['dispatch_ms']) - float(pair['measurements']['dispatch_ms'])
             for pair in pairs.values()]
    reduction = 100 * (1 - byte_counts['measurements'] / byte_counts['screenshot'])
    print(f'SDCP faster on {sum(gain > 0 for gain in gains)}/{len(pairs)} frames; '
          f'{reduction:.1f}% fewer observation bytes')


if __name__ == '__main__':
    main()
