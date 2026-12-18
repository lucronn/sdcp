"""Reconcile the saved Parquet files and the original organizer receipts."""
import hashlib
import json
from pathlib import Path

from submission_output import audit_file


ROOT = Path(__file__).resolve().parent
RECORDS = ROOT / 'records'
ENTRY = 'cda4254225dc65fe30ea38c5b19fc6caf130be8aae94ff3205749c33dd46f65c'
AGENT = '02ae2dbd6946a780e8b6464e344e46f3990226151e72188f8d5ea002f894489c'


def read(file):
    return json.loads(file.read_text())


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def check():
    entries = {}
    slots = [('save-competition', 'competitions/generalist-gaming-agent'),
             ('save-dataset', 'generalist-gaming-agent'),
             ('participant', 'competitions/generalist-gaming-agent')]
    for name, layout in slots:
        entry = read(RECORDS/name/'entry.json')
        assert entry['notebook_sha256'] == ENTRY and entry['agent_sha256'] == AGENT
        assert entry['cells'] == 11 and len(set(entry['compiled_helpers'])) == 6
        assert entry['sdk_path'] == f'/kaggle/input/{layout}/kaggle_evaluation/gga/gga_inference_server.py'
        entries[name] = entry['cells']
    scores = {}
    fallback = read(RECORDS/'fallback-participant/entry.json')
    assert fallback['notebook_sha256'] == ENTRY and fallback['agent_sha256'] == AGENT
    assert fallback['compiled_helpers'] == [] and fallback['cells'] == 11
    for name in ('save-competition', 'save-dataset', 'gateway', 'fallback-gateway', 'mac-practice', 'previous-circuit'):
        file = RECORDS/name/'submission.parquet'
        audited = audit_file(file)
        if name.startswith('save-'):
            assert audited == {'kind': 'save_placeholder', 'rows': [{'game_id': 'placeholder', 'score': 0.0}]}
        else:
            assert audited['kind'] == 'game_rows'
            info = read(file.with_name('gga_run_details.json'))
            details = {g['game_id']: g for g in info['per_game_results']}
            games = {'off_line', 'asteroid_capitalist', 'blarglike', 'cavebots'} if name == 'previous-circuit' else {'off_line'}
            assert set(details) == games
            for row in audited['rows']:
                raw = details[row['game_id']]
                assert raw['score'] is None and raw['normalized_score'] == row['score'] == 0.0
                assert raw['status'] == 'ok' and row['reading'] == 'unavailable'
                assert raw['steps'] >= 140 and raw['dropped'] == raw['action_errors'] == 0
                assert raw['render_stats']['game_s'] == 30 and raw['render_stats']['wall_capped_s'] is None
                row['decisions'] = raw['steps']
        scores[name] = {'file_sha256': digest(file), **audited}
    assert read(RECORDS/'gateway/result.json') == {'Succeeded': True}
    assert read(RECORDS/'fallback-gateway/result.json') == {'Succeeded': True}
    assert read(RECORDS/'provenance.json')['harness_commit'] == '5069720c6bd5b522081fedc2257be4952b14ae92'
    assert read(RECORDS/'provenance.json')['split'] == 'public'
    m = read(RECORDS/'mac-practice/practice.json')
    assert m['gateway_reading'] == 'unavailable' and m['gateway_row'] == {'game_id': 'off_line', 'score': 0.0}
    assert m['notebook_sha256'] == ENTRY and m['source_sha256'] == AGENT
    hud = m['practice_score']
    assert hud['value'] == 167 and hud['unit'] == 'points' and hud['picture']['score'] == 167
    assert digest(RECORDS/'mac-practice'/hud['picture']['image']) == hud['picture']['sha256']
    return {'notebook_sha256': ENTRY, 'cells_per_mode': entries, 'race_hud_points': hud['value'], 'outputs': scores}


if __name__ == '__main__':
    print(json.dumps(check(), indent=2))
