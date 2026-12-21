"""Recompute the practice comparisons from gateway files, game pictures and turn logs."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import statistics
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import polars as pl


HERE = Path(__file__).resolve().parent
ARCHIVES = {'archive': HERE.parent/'submission-output/public-roster/mac-public.tar.xz',
            'september-maze': HERE/'september-maze.tar.xz',
            'september-circuit': HERE/'september-circuit.tar.xz',
            'single-race': HERE/'single-race.tar.xz'}
SELECTED = '83d1f80ffa29853c51b1d9dd62fc673c6b021e6e684957a10cfda8d204f94b0e'
HISTORIC = '70d7e798e175df4b0bbc8d31b95118c49d965bafff5b9ef9f17085691a9ffae2'


def read_json(path):
    return json.loads(path.read_bytes())


def check_sdk_examples(source, official):
    """Exercise the real maze floor and upper cap, and a missing measurement, from the CLI."""
    with TemporaryDirectory() as tmp:
        path = Path(tmp)/'practice.json'
        for score, target in [(None,None), (0,0.0), (1,0.0), (2,1/901), (902,1.0), (1804,1.0)]:
            receipt = dict(game='blarglike', raw_score=None, gateway_row={'game_id':'blarglike', 'score':0.0})
            if score is not None:
                receipt['displayed_peak'] = dict(floor=1, battery=30, nutrients=score, score=score)
            data = json.dumps(receipt).encode()
            path.write_bytes(data)
            result = subprocess.check_output([sys.executable, str(source/'practice_scores.py'), str(path),
                                              '--official', str(official)])
            measured = json.loads(result)['comparisons']['observed']
            assert measured['value'] == score and measured['normalized'] == target and path.read_bytes() == data
        print('Organizer ZIP: six missing, zero, floor and cap examples verified')


def pictured(folder, record, turns):
    data = (folder/record['image']).read_bytes()
    digest = sha256(data).hexdigest()
    assert digest == turns[record['frame']]['image_sha256']
    if 'sha256' in record:
        assert digest == record['sha256']
    return data


def observed(episode, folder, turns, date):
    game = episode['game']
    if game == 'off_line':
        from agent import track_image
        from race_score import read_race_score, summarize_races
        racing = summarize_races((t['frame'], t['race_screen'], t['race_score']) for t in turns.values())
        photo = episode['racing_peak_picture']
        assert read_race_score(track_image(pictured(folder, photo, turns))) == (photo['screen'], photo['score'])
        assert photo['score'] == racing['best_visible']
        return {'observed': (photo['score'], False)}
    if game == 'blarglike':
        from dungeon_feedback import counter_state
        from dungeon_movement import pictured_hud
        from practice_notebook import pictured_daily_date
        scores = []
        for attempt in episode['maze_attempts']:
            for field in ('opening', 'peak', 'depletion'):
                photo = attempt[field]
                if photo is None:
                    continue
                data = pictured(folder, photo, turns)
                hud = pictured_hud(data)
                assert hud == {k: photo[k] for k in ('floor', 'nutrients', 'battery', 'score')}
                if field == 'opening' and attempt['ordinal'] == 1:
                    assert pictured_daily_date(data) == date == episode['opening_layout']['pictured_date']
                if field == 'peak':
                    scores.append(hud['score'])
                if field == 'depletion' and date == '2026-09-14' and attempt['ordinal'] == 4:
                    assert data == (HERE/'floor-seven.jpg').read_bytes()
        assert max(scores) == max(t['hud']['score'] for t in turns.values() if counter_state(t.get('hud')))
        return {'observed': (max(scores), False)}
    if game == 'cavebots':
        from cave_practice import scene
        interval = episode['cave_survival']['best_battle_hud_interval']
        start, end = (interval[key+'_frame'] for key in ('start', 'end'))
        assert all(turns[frame]['cave_scene'] == 'battle' for frame in range(start, end+1, 4))
        for name, frame in [('start', start), ('end', end)]:
            assert scene(pictured(folder, dict(interval['images'][name], frame=frame), turns)) == 'battle'
        assert episode['cave_survival']['best_displayed_defeat_duration_s'] is None
        assert math.isclose(interval['duration_s'], turns[end]['seconds'] - turns[start]['seconds'])
        return {'observed': (math.floor(interval['duration_s']), True)}
    assert game == 'asteroid_capitalist'
    from practice_hud import confirmed_flight_earnings, pictured_panel, read_flight_menu, read_panel
    flight = confirmed_flight_earnings(turns.values())
    assert flight == episode['flight_earnings']
    balances = [leg['result_cash'] if leg['result_cash'] is not None else leg['confirmed_peak']
                for leg in flight['legs'] if leg['reliable']]
    assert len(balances) == len(flight['legs']) and sum(balances) == flight['confirmed_dollars']
    for name in ('last-result', 'last-hud'):
        path = folder/(name+'.json')
        if path.exists():
            record = read_json(path)
            data = pictured(folder, dict(record, image=name+'.jpg'), turns)
            if name == 'last-hud':
                assert read_panel(pictured_panel(data))['cash'] == record['cash']
            elif 'result_cash' in record:
                assert read_flight_menu(data)['result_cash'] == record['result_cash']
    return {'highest_single_balance': (max(balances), False), 'sum_across_lives': (sum(balances), False)}


def verify_case(name, root, source, official, registry):
    saved, details = read_json(root/'practice.json'), read_json(root/'gga_run_details.json')
    archive = name == 'archive'
    expected = read_json(HERE/(name+'.json'))
    rows = {r['game']: r for r in expected.get('games', [expected])}
    parquet = {r['game_id']: r for r in pl.read_parquet(root/'submission.parquet').to_dicts()}
    raw = {r['game_id']: r for r in details['per_game_results']}
    assert rows.keys() == parquet.keys() == raw.keys()
    episodes = saved.get('episodes', [saved])
    assert len(episodes) == len(rows)
    count = 0
    for episode in episodes:
        game = episode['game']
        folder = root/episode['evidence_directory']
        reading, gateway = rows[game], raw[game]
        assert episode['notebook_sha256'] == (HISTORIC if archive else SELECTED)
        assert reading['raw_score'] == episode['raw_score'] == gateway['score'] is None
        assert reading['gateway_row'] == episode['gateway_row'] == parquet[game] == dict(game_id=game, score=0.0)
        assert reading['complete'] and gateway['status'] == 'ok'
        assert reading['minutes'] == episode['minutes']
        assert reading['game_s'] == 60 * reading['minutes'] == gateway['render_stats']['game_s']
        turns = {t['frame']: t for t in map(json.loads, (folder/'turns.jsonl').read_text().splitlines())}
        assert list(turns) == list(range(4, round(reading['game_s']*20), 4))
        assert len(turns) == episode['steps'] == gateway['steps'] == gateway['cadence_stats']['replies']
        assert all(t['seconds'] == t['frame']/20 and len(t['image_sha256']) == 64 for t in turns.values())
        rule = reading['rule']
        assert rule == registry[game]
        reference = rule['reference']
        floor = max(rule.get('floor', 0), rule.get('idle', 0))
        values = observed(episode, folder, turns, '2026-01-01' if archive else '2026-09-14')
        assert values.keys() == reading['comparisons'].keys()
        for key, (value, minimum) in values.items():
            actual = reading['comparisons'][key]
            assert (actual['value'], actual['lower_bound'], actual['unavailable']) == (value, minimum, None)
            assert math.isclose(actual['normalized'], min(1, max(0, (value-floor)/(reference-floor))))
        if name in ('september-circuit', 'single-race'):
            assert episode['practice_reference'] == reading
            assert read_json(folder/'practice.json')['practice_reference'] == reading
        count += len(turns)
    if 'means' in expected:
        assert rows.keys() == registry.keys()
        for scenario, comparison in expected['means'].items():
            cases = [r['comparisons'][scenario if g == 'asteroid_capitalist' else 'observed'] for g,r in rows.items()]
            assert math.isclose(comparison['mean'], statistics.mean(r['normalized'] for r in cases))
            assert comparison['lower_bound'] == any(r['lower_bound'] for r in cases)
        if name == 'september-circuit':
            assert saved['practice_reference_means'] == expected['means']
    if official is not None:
        output = subprocess.check_output([sys.executable, str(source/'practice_scores.py'), str(root),
                                          '--official', str(official)])
        assert json.loads(output) == expected
    print(f'{name}: {len(rows)} games, {count:,} decisions, pictures and score rows verified')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', required=True, type=Path, help='Extracted practice source with the recorder update')
    parser.add_argument('--official', type=Path, help='Also replay the reports using the original organizer ZIP')
    parser.add_argument('--case', choices=ARCHIVES, action='append')
    args = parser.parse_args()
    source = args.source.resolve()
    sys.path.insert(0, str(source))
    registry = read_json(HERE/'organizer.json')
    if args.official:
        with ZipFile(args.official) as kit:
            assert all(sha256(kit.read(name)).hexdigest() == digest for name,digest in registry['files'].items())
        check_sdk_examples(source, args.official.resolve())
    for name in args.case or ARCHIVES:
        with TemporaryDirectory() as tmp, tarfile.open(ARCHIVES[name]) as bundle:
            bundle.extractall(tmp, filter='data')
            verify_case(name, Path(tmp), source, args.official, registry['scoring'])


if __name__ == '__main__':
    main()
