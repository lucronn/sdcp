"""Check the unmodified organizer circuit, the other stock games and both save layouts."""
import argparse
import importlib.util
import json
from pathlib import Path

import polars as pl

HERE = Path(__file__).resolve().parent
SITE = HERE.parents[3]
REPORT = SITE / 'benchmarks/submission-output/selected-notebook/report.py'


def read(path):
    return json.loads(path.read_bytes())


def mac_circuit(root, builds):
    spec = importlib.util.spec_from_file_location('selected_entry_report', REPORT)
    reporter = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(reporter)
    reports = {role: reporter.summarize(root / f'mac-{role}', identity['notebook'])
               for role, identity in builds.items()}
    games = {}
    for name, old in reports['release']['games'].items():
        new = reports['trial']['games'][name]
        assert old['seed'] == new['seed'] and old['seconds'] == new['seconds'] == 30
        turns = []
        for role in ('release','trial'):
            folder = root / f'mac-{role}' / 'games' / name
            turns.append([json.loads(line) for line in (folder / 'turns.jsonl').read_bytes().splitlines()])
        assert [r['frame'] for r in turns[0]] == [r['frame'] for r in turns[1]] == list(range(4,600,4))
        matching = sum((a['tool'], a['params']) == (b['tool'], b['params'])
                       for a,b in zip(*turns, strict=True))
        photos = sum(a['image_sha256'] == b['image_sha256'] for a,b in zip(*turns, strict=True))
        assert old['replies'] == new['replies'] == 149
        for report in (old,new):
            assert not report['missing_frames'] and not report['problems'] and not any(report['errors'].values())
        games[name] = dict(controls=matching, decision_pictures=photos, per_driver_replies=149,
                           seed=old['seed'], raw_score=new['raw_score'], saved_score=new['saved_score'])
    return games


def measure(root, study=HERE.parent):
    builds = read(study / 'builds.json')
    trial = read(study / 'package.json')
    mac = mac_circuit(root, builds)
    stock = root / 'stock'
    ubuntu = {}
    for name in ('blarglike','cavebots','asteroid_capitalist'):
        directory = stock / name
        results = read(directory / 'comparison.json')
        assert results['passed'] and results['complete']
        for role in ('release','trial'):
            log = read(directory / 'players' / f'{name}-{role}' / 'practice.json')
            assert log['notebook_sha256'] == builds[role]['notebook'] and log['source_sha256'] == builds[role]['agent']
        ubuntu[name] = results
    result = read(stock / 'saves/saves/saves.json')
    for layout in ('nested','flat'):
        dest = stock / 'saves/saves' / layout
        entry = read(dest / 'entry.json')
        assert entry['notebook_sha256'] == result[layout]['notebook'] == trial['notebook']
        assert sorted(entry['compiled_helpers']) == sorted(trial['native_helpers'])
        assert pl.read_parquet(dest / 'submission.parquet').to_dicts() == result[layout]['rows'] == [{'game_id':'placeholder', 'score':0.0}]
        result[layout]['compiled_helpers'] = sorted(entry['compiled_helpers'])
    kit = read(SITE / 'benchmarks/submission-output/selected-notebook/kit.json')
    return dict(builds=builds, organizer_zip_sha256=kit['zip_sha256'], mac=mac, ubuntu=ubuntu, saves=result)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('local_root', type=Path)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    result = measure(args.local_root)
    path = HERE / 'stock.json'
    if args.check:
        assert read(path) == result
    else:
        path.write_text(json.dumps(result, indent=2) + '\n')
