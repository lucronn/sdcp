"""Measure gateway round trips on identical recorded requests before the two racers diverge."""
import argparse
from math import ceil, isfinite
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'visible-lookahead'))
from pair import read, save
sys.path.insert(0, str(HERE.parent / 'return-reserve'))
from assess import parsed


def times(values):
    ordered = sorted(values)
    return dict(median_ms=round(median(ordered),3), p95_ms=ordered[ceil(.95*len(ordered))-1])


def measure(root, study=HERE):
    repeats = read(study/'repeats.json') if (study/'repeats.json').exists() else {}
    result = {}
    pooled = []
    for group in ('primary','unseen'):
        comparisons = read(study/(group+'.json'))['comparisons']
        for road, compared in comparisons.items():
            folder = root / (group+'-repeat' if road in repeats.get(group,[]) else group) / road
            bounds = [v for v in (compared['first_different_request'], compared['first_different_picture']) if v is not None]
            cutoff = min(bounds) if bounds else float('inf')
            clocks = []
            for role in ('release','trial'):
                race = folder / (road+'-'+role)
                kept = {}
                for packet, turn in zip(parsed(race,'packets.jsonl'), parsed(race,'turns.jsonl'), strict=True):
                    frame = turn['frame']
                    assert frame == packet['frame'] and packet['image'] == turn['image_sha256']
                    if frame > cutoff:
                        break
                    elapsed = turn['relay_ms']
                    assert isfinite(elapsed) and elapsed >= 0
                    kept[(frame,packet['request_sha256'])] = elapsed
                clocks.append(kept)
            exact = sorted(clocks[0].keys() & clocks[1].keys())
            pairs = [(clocks[0][k], clocks[1][k]) for k in exact]
            assert pairs
            pooled.extend(pairs)
            result[road] = dict(matched=len(pairs), first_frame=exact[0][0], last_frame=exact[-1][0],
                                release=times([a for a,b in pairs]), trial=times([b for a,b in pairs]))
    return dict(roads=result, matches=len(pooled), release=times([a for a,b in pooled]),
                trial=times([b for a,b in pooled]), median_paired_change_ms=round(median(b-a for a,b in pooled),3))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('recordings',type=Path)
    cli.add_argument('--study',type=Path,default=HERE)
    cli.add_argument('--check',action='store_true')
    args = cli.parse_args()
    study = args.study.resolve()
    actual = measure(args.recordings.resolve(), study)
    if args.check:
        assert actual == read(study/'reply-times.json')
    else:
        save(study/'reply-times.json', actual)
    print(actual['matches'], actual['release'], actual['trial'], actual['median_paired_change_ms'])
