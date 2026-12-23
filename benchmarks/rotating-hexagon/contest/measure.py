"""Reconcile published controls, game clocks, pictures and on-screen scores for each paired run."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
from statistics import median
import sys

import polars as pl

HERE = Path(__file__).resolve().parent
PUZZLE = HERE.parent
sys.path.insert(0, str(PUZZLE))
from records import read, save, timeline


def lines(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def timing(folder, entries):
    rows = lines(folder / 'decision-timings.jsonl')
    assert [row['frame'] for row in rows] == [entry['frame'] for entry in entries]
    assert all(row['ok'] and row['relay_ms'] == entry['relay_ms'] for row, entry in zip(rows, entries, strict=True))
    fields = {'agent_cpu_ms': [row['agent_thread_cpu_ns'] / 1e6 for row in rows],
              'relay_ms': [row['relay_ms'] for row in rows]}
    return {name: dict(median=round(median(values), 3), p95=round(sorted(values)[ceil(.95*len(values))-1], 3))
            for name, values in fields.items()}


def recording(folder, course, identity, score_labels):
    receipt = read(folder / 'practice.json')
    native, = read(folder / 'gga_run_details.json')['per_game_results']
    saved, = pl.read_parquet(folder / 'submission.parquet').to_dicts()
    packets, frames = timeline(folder)
    entries = lines(folder / 'turns.jsonl')
    assert (receipt['game'], receipt['practice_date'], receipt['practice_seed_salt']) == (course['game'], course['day'], course['salt'])
    assert (receipt['notebook_sha256'], receipt['source_sha256']) == (identity['notebook'], identity['agent'])
    assert saved == receipt['gateway_row'] and saved['game_id'] == course['game'] == native['game_id']
    assert receipt['raw_score'] == native['score'] and receipt['seed'] == native['seed']
    assert receipt['steps'] == len(entries) == len(packets)
    assert all((packet['frame'], packet['image']) == (entry['frame'], entry['image_sha256'])
               for packet, entry in zip(packets, entries, strict=True))
    for key in set(frames.values()):
        assert sha256((folder / 'pictures' / (key+'.jpg')).read_bytes()).hexdigest() == key
    scheduled = course['seconds'] * 20
    inputs = {e['frame']: [e['tool'], e['params']] for e in entries}
    assert len(inputs) == len(entries)
    clock = (sorted(frames) == list(range(1, scheduled-3)) and list(inputs) == list(range(4, scheduled, 4))
             and native['picture_stats']['drawn'] == scheduled and native['elapsed_s'] == course['seconds']
             and native['cadence_stats']['replies'] == len(entries))
    clean = (native['status'] == 'ok' and receipt['wall_capped_s'] is None
             and not any((receipt['refused'], receipt['dropped'], receipt['agent_errors'], native['action_errors'],
                          native['cadence_stats']['dropped'], native['render_stats']['input_timeouts'])))
    score = receipt['practice_score']
    witness = score['picture']
    if witness and witness.get('sha256'):
        assert sha256((folder / witness['image']).read_bytes()).hexdigest() == witness['sha256']
    end = frames[max(frames)]
    if course['game'] == 'rotation':
        assert not {'game_id','title','genre'}.intersection(packets[0]['info'])
        value = score_labels[end]
        assert value is None or (type(value) is int and value >= 0)
        board = dict(value=value, unit='points', evidence='final game screen', picture=end)
    else:
        board = score
    result = dict(seed=native['seed'], game_s=native['elapsed_s'], drawn=native['picture_stats']['drawn'],
                  decisions=len(entries), delivered=len(frames), distinct_pictures=len(set(frames.values())),
                  clock=clock, clean=clean, raw_score=native['score'], written_score=saved['score'],
                  controls=dict(Counter(e['tool'] for e in entries)), score=board, final_picture=end)
    if course['game'] != 'rotation':
        result['timings'] = timing(folder, entries)
    return result, inputs, frames


def matching(left, right):
    ticks = sorted(left.keys() | right.keys())
    differences = [t for t in ticks if left.get(t) != right.get(t)]
    return dict(ticks=len(ticks), matching=len(ticks)-len(differences), first_difference=next(iter(differences), None))


def measure(root):
    courses = read(HERE / 'courses.json')
    labels = read(HERE / 'scores.json')
    first = read(PUZZLE / 'builds.json')
    ids = dict(release=first['release'], start=first['trial'], steering=read(PUZZLE / 'turns/builds.json')['trial'])
    pairs = {}
    crops = set()
    for name, course in courses.items():
        evidence = root / name / 'evidence'
        host = read(evidence / 'host.json')
        assert (host['os'], host['arch'], host['course']) == ('Linux', 'x86_64', name)
        assert host['participants'] == {r: ids[r]['notebook'] for r in course['order']}
        assert host['stage']['notebook'] == ids['release']['notebook'] and host['stage']['verified_files'] == 102
        attempts = {}
        for attempt in ('first','repeat'):
            folder = evidence / attempt
            if not folder.is_dir():
                continue
            rows = {}
            for role in course['order']:
                rows[role] = recording(folder / role, course, ids[role], labels)
            (control, ci, cf), (steering, si, sf) = [rows[r] for r in ('start' if course['game']=='rotation' else 'release', 'steering')]
            assert control['seed'] == steering['seed']
            controls, pictures = matching(ci, si), matching(cf, sf)
            clocks = all(row[0]['clock'] for row in rows.values())
            eligible = clocks and all(row[0]['clean'] for row in rows.values())
            if course['game'] == 'rotation':
                crops.update([control['final_picture'], steering['final_picture']])
                scores = [row[0]['score']['value'] for row in rows.values()]
                passed = eligible and all(v is not None for v in scores) and steering['score']['value'] >= control['score']['value']
            else:
                passed = (eligible and controls['matching'] == 149 and pictures['matching'] == 596
                          and control['score'] == steering['score'] and control['score']['value'] is not None
                          and control['raw_score'] == steering['raw_score'] and control['written_score'] == steering['written_score'])
            attempts[attempt] = dict(players={k: v[0] for k,v in rows.items()}, full_clock=clocks,
                                     controls=controls, pictures=pictures, passed=passed)
        assert 'first' in attempts
        if 'repeat' in attempts:
            assert not attempts['first']['full_clock']
        selected = 'repeat' if 'repeat' in attempts else 'first'
        pairs[name] = dict(attempts=attempts, selected_attempt=selected)
    assert crops == set(labels)
    selected = {n: p['attempts'][p['selected_attempt']] for n,p in pairs.items()}
    puzzles = [p for n,p in selected.items() if courses[n]['game']=='rotation']
    totals = {}
    for role in ('start','steering'):
        values = [p['players'][role]['score']['value'] for p in puzzles]
        totals[role] = sum(values) if all(v is not None for v in values) else None
    saves = root / 'off_line/evidence/saves'
    summary = read(saves / 'saves.json')
    assert set(summary) == {'flat','nested'}
    for layout, relative in (('nested','competitions/generalist-gaming-agent'),('flat','generalist-gaming-agent')):
        entry = read(saves / layout / 'entry.json')
        rows = pl.read_parquet(saves / layout / 'submission.parquet').to_dicts()
        assert entry['notebook_sha256'] == ids['steering']['notebook'] and entry['agent_sha256'] == ids['steering']['agent']
        assert entry['cells'] == summary[layout]['cells'] and len(entry['compiled_helpers']) == 6
        assert rows == summary[layout]['rows'] == [{'game_id':'placeholder','score':0.0}]
        assert Path(entry['sdk_path']).is_relative_to(Path('/kaggle/input') / relative)
    passed = all(row['passed'] for row in selected.values()) and None not in totals.values() and totals['steering']>totals['start']
    return dict(pairs=pairs, puzzle_totals=totals, saves=summary, passed=passed,
                selected=ids['steering' if passed else 'release']['notebook'])


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('directory', type=Path)
    cli.add_argument('--check', action='store_true')
    args = cli.parse_args()
    results = measure(args.directory.resolve())
    if args.check:
        assert results == read(HERE / 'results.json')
    else:
        save(HERE / 'results.json', results)
    print({k:v['attempts'][v['selected_attempt']]['passed'] for k,v in results['pairs'].items()},
          results['puzzle_totals'],results['passed'])
