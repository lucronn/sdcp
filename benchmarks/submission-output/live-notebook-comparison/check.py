"""Verify qualification directly from the original practice and comparison receipts."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

CURRENT = 'fb184860d97e0cb088fa64047704091700e839dff8bca69f405e422f5de4559f'
PARENT = '5179f24b0d4e0d64fd04cc714d7ee3dce7f82ae7506ceff3c6677c38bce3e1b8'
OLDER = '9418d7f8a6428ffe1605d23afd75d110a9a20f9f17562fb35bec974b57eba4f7'


def read(file):
    return json.loads(file.read_bytes())


def lines(file):
    return [json.loads(line) for line in file.read_bytes().splitlines()]


def move(row):
    return {key: row[key] for key in ('tool', 'params')}


def outcome(row):
    # The host's run/arrival times can vary within one camera interval.
    return {key: value for key, value in row['previous'].items()
            if key not in ('wall_latency_s', 'run_frame', 'received_frame')}


def study(root, host, board=False):
    game, candidate = ('board', 'older') if board else ('maze', 'parent')
    roles = ['selected', candidate, 'paired']
    prefix = host + '-' + game + '-'
    folders = [root/(prefix+role) for role in roles]
    receipts = [read(f/'practice.json') for f in folders]
    native = [read(f/'gga_run_details.json')['per_game_results'][0] for f in folders]
    logs = [lines(f/'turns.jsonl') for f in folders]
    comparison = read(folders[2]/'comparison/comparison.json')
    paired = lines(folders[2]/'comparison/turns.jsonl')
    clocks = [read(root/(f.name+'-clock.json')) for f in folders]
    decision_count, seconds = (74, 15) if board else (149, 30)
    grid = list(range(4, int(seconds*20), 4))
    older_hash = OLDER if board else PARENT
    checks = {}
    checks['release_identities'] = (
        [r['notebook_sha256'] for r in receipts] == [CURRENT, older_hash, CURRENT]
        and comparison['driver_notebook'] == CURRENT and comparison['comparison_notebook'] == older_hash)
    checks['complete_games'] = all(c['exit'] == 0 for c in clocks) and all(
        r['game_s'] == seconds and r['steps'] == decision_count and r['wall_capped_s'] is None
        and all(r[k] == 0 for k in ('agent_errors','refused','dropped')) for r in receipts)
    checks['original_draw_and_input'] = all(
        r['status'] == 'ok' and r['picture_stats']['drawn'] == seconds*20
        and r['action_errors'] == r['dropped'] == r['render_stats']['input_timeouts'] == 0
        and r['cadence_stats']['refused'] == r['cadence_stats']['replaced'] == 0 for r in native)
    checks['decision_grid'] = all([x['frame'] for x in log] == grid for log in logs)
    drive, other, shared = logs
    checks['driver_actions'] = [move(x) for x in drive] == [move(x) for x in shared]
    checks['driver_cameras'] = [x['image_sha256'] for x in drive] == [x['image_sha256'] for x in shared]
    checks['driver_acknowledgments'] = [outcome(x) for x in drive] == [outcome(x) for x in shared]
    checks['driver_result'] = receipts[0]['gateway_row'] == receipts[2]['gateway_row'] and receipts[0].get('displayed_peak') == receipts[2].get('displayed_peak')
    index = next((j for j,(a,b) in enumerate(zip(drive,other)) if move(a) != move(b)), None)
    count = len(drive) if index is None else index+1
    checks['candidate_cameras_until_stop'] = [x['image_sha256'] for x in drive[:count]] == [x['image_sha256'] for x in other[:count]]
    checks['candidate_acknowledgments_until_stop'] = [outcome(x) for x in drive[:count]] == [outcome(x) for x in other[:count]]
    checks['paired_prefix'] = len(paired) == count and all(
        row['frame'] == d['frame'] and row['game'] == receipts[2]['game']
        and row['image_sha256'] == d['image_sha256'] and row.get('driver') == move(d)
        and row.get('comparison') == move(o) and re.fullmatch('[0-9a-f]{64}', row['request_sha256'])
        for row,d,o in zip(paired,drive,other))
    if board:
        checks['first_difference'] = (index is not None and comparison['status'] == 'different_action'
            and comparison['matched_prefix'] == index and paired and paired[-1] == comparison['first_stop']
            and sha256((folders[2]/'comparison/difference.jpg').read_bytes()).hexdigest() == drive[index]['image_sha256'])
    else:
        checks['all_moves_agree'] = index is None and comparison['status'] == 'matched_observations' and comparison['matched_prefix'] == decision_count
    checks['all_driver_replies_accounted_for'] = comparison['observed'] == decision_count
    elapsed = [item['elapsed'] for item in clocks]
    ratio = elapsed[2] / sum(elapsed[:2])
    if not board:
        checks['wall_time_at_most_70_percent'] = ratio <= .70
    arrival_variations = sum(a['previous'].get('run_frame') != b['previous'].get('run_frame') for a,b in zip(drive,shared))
    return dict(qualified=all(checks.values()), checks=checks, roles=roles, seeds=[r['seed'] for r in receipts],
                seconds=seconds, turns=[len(log) for log in logs], drawn=[r['picture_stats']['drawn'] for r in native],
                paired_status=comparison['status'], matched_prefix=comparison['matched_prefix'],
                first_difference=comparison['first_stop'], elapsed_seconds=dict(zip(roles, elapsed)), paired_ratio=ratio,
                driver_run_frames_different_between_runs=arrival_variations, driver_peak=receipts[2].get('displayed_peak'),
                gateway_rows=[r['gateway_row'] for r in receipts])


if __name__ == '__main__':
    root = Path(sys.argv[1]); host = sys.argv[2]; board = '--board' in sys.argv[3:]
    result = study(root,host,board)
    dst = root/(host+('-board' if board else '-maze')+'-comparison.json')
    dst.write_text(json.dumps(result,indent=2)+'\n')
    print(dst.name, {k:v for k,v in result['checks'].items() if not v}, result['paired_ratio'], flush=True)
    sys.exit(0 if result['qualified'] else 1)
