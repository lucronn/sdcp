"""Recount every stored hidden sample and check the published game comparisons."""
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def verify():
    game = json.loads((HERE/'results.json').read_bytes())
    gains = []
    completed = True
    for course, pair in game['courses'].items():
        a,b = pair['release'],pair['trial']
        assert a['seed'] == b['seed']
        for run in (a,b):
            assert run['occupied_bays'] == (run['changes'][-1]['bays'] if run['changes'] else [])
            assert run['turns'] + len(run['missing_decision_frames']) == 449
            assert run['pictures'] + len(run['missing_picture_frames']) == 1796
        if course != 'june':
            gains.append(len(b['occupied_bays'])-len(a['occupied_bays']))
            completed &= pair['comparison']['complete'] and pair['comparison']['matched']
    assert game['fresh_bay_differences'] == gains
    assert game['transfer_pass'] == (completed and max(gains)>0 and min(gains)>=0)

    report = json.loads((HERE/'strips.json').read_bytes())
    archive = (HERE/'strips.windows.json.gz').read_bytes()
    assert sha256(archive).hexdigest() == report['window_records_sha256']
    totals = {group:Counter() for group in ('all','mixed')}
    mixed = total = extra = 0
    for name, rows in json.loads(gzip.decompress(archive)).items():
        cases = 0
        for row in rows:
            mask = (1<<row['width'])-1
            a,b = row['foreground'],row['background']
            assert not (a & b or (a|b|row['actual']|row['old']) & ~mask)
            edge = row['actual'] not in (0,mask)
            cases += edge
            for i in range(row['width']):
                bit = 1<<i
                truth = bool(row['actual'] & bit)
                if a & bit:
                    outcome = 'true_foreground' if truth else 'false_foreground'
                elif b & bit:
                    outcome = 'false_background' if truth else 'true_background'
                else:
                    outcome = 'unknown_foreground' if truth else 'unknown_background'
                totals['all'][outcome] += 1
                if edge:
                    totals['mixed'][outcome] += 1
                    extra += int(truth and bool(a & bit)) - int(truth and bool(row['old'] & bit))
        assert len(rows) == report['courses'][name]['windows']
        assert cases == report['courses'][name]['mixed_windows']
        mixed += cases
        total += len(rows)
    assert (total,mixed) == (report['total']['windows'],report['total']['mixed_windows'])
    for group in totals:
        assert Counter(report['total']['totals'][group]['history']) == totals[group]
    count = totals['all']
    right = count['true_foreground']+count['true_background']
    errors = count['false_foreground']+count['false_background']
    acc = right/(right+errors) if right+errors else 0
    reports = count['true_foreground']+count['false_foreground']
    false = count['false_foreground']/reports if reports else 1
    m = totals['mixed']
    known = sum(v for k,v in m.items() if not k.startswith('unknown'))
    cov = known/sum(m.values()) if sum(m.values()) else 0
    assert report['checks'] == dict(accuracy=acc,false_foreground_fraction=false,mixed_coverage=cov,
        extra_correct_foreground_on_mixed=extra,passed=mixed>=75 and acc>=.995 and false<=.001 and cov>=.5 and extra>0)
    print(f"{total} hidden windows, {mixed} straddled an edge; {right}/{right+errors} reported samples correct.")
    print(f"Fresh frogs-home differences {gains}; game gate {game['transfer_pass']}; observation gate {report['checks']['passed']}.")


if __name__ == '__main__':
    verify()
