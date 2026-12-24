"""Compare original practice, notebook and timing records without running a game."""
import argparse
from hashlib import sha256
import json
from pathlib import Path


DRIVER = 'bca3881bd79c024cc4a918f67754b10908334b49602d8b506288474e31bdea80'
EARLIER = '47760a77a7a5558c3b9bd46a32ef85867b65c9c1715b84ace0f0d0ccce5f8cbd'


def read(path):
    return json.loads(path.read_bytes())


def lines(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def move(turn):
    return {key: turn[key] for key in ('tool', 'params')}


def clock(root, name):
    path = root / (name + '-clock.json')
    if path.exists():
        record = read(path)
        assert record['exit'] == 0
        return record['seconds']
    # The first Mac reference used /usr/bin/time -p.
    return float(next(line.split()[1] for line in (root / (name + '.stderr')).read_text().splitlines() if line.startswith('real ')))


def replay(root, name, original, actions, difference=None, notebook=EARLIER):
    output = root / name
    result = read(output / 'comparison.json')
    assert result['driver_notebook'] == DRIVER and result['comparison_notebook'] == notebook
    assert result['recorded_turns'] == len(original)
    count = len(actions) if difference is None else difference + 1
    rows = lines(output / 'turns.jsonl')
    assert len(rows) == count
    for row, turn, expected in zip(rows, original[:count], actions[:count], strict=True):
        assert row['frame'] == turn['frame'] == expected['frame']
        assert row['image_sha256'] == turn['image_sha256'] == expected['image_sha256']
        assert row['request_sha256'] == turn['recorded_request']['sha256']
        assert row['comparison'] == move(expected) and row['driver'] == move(turn)
    if difference is None:
        assert result['status'] == 'matched_observations' and result['matched_prefix'] == len(rows)
    else:
        assert result['status'] == 'different_action' and result['matched_prefix'] == difference
        assert result['first_difference'] == rows[-1]
        assert sha256((output / 'difference.jpg').read_bytes()).hexdigest() == rows[-1]['image_sha256']
    return {'wall_seconds': clock(root, name), 'matched': result['matched_prefix'], 'requests_sent': count}


def study(root, board=False, independent_earlier=False):
    case = 'board' if board else 'maze'
    full = [case + '-live', case + '-capture']
    if board or independent_earlier:
        full.append(case + '-earlier-live')
    logs, sources, native = [], [], []
    for name in full:
        folder = root / name
        src = read(folder / 'practice.json')
        row, = read(folder / 'gga_run_details.json')['per_game_results']
        assert row['status'] == 'ok' and row['steps'] == row['cadence_stats']['replies'] == src['steps'] == 149
        assert row['picture_stats']['drawn'] == 600 and not row['render_stats']['input_timeouts']
        assert src['game_s'] == 30 and not any(src[k] for k in ('agent_errors', 'dropped', 'refused'))
        assert src['decision_grid']['unobserved_points'] == 0
        turns = lines(folder / 'turns.jsonl')
        assert [turn['frame'] for turn in turns] == list(range(4, 600, 4))
        logs.append(turns)
        sources.append(src)
        native.append(row)
    assert len({row['seed'] for row in sources}) == 1
    assert sources[0]['notebook_sha256'] == sources[1]['notebook_sha256'] == DRIVER
    if len(sources) == 3:
        assert sources[2]['notebook_sha256'] == EARLIER
    reference, captured = logs[:2]
    assert [move(t) for t in reference] == [move(t) for t in captured]
    assert [t['image_sha256'] for t in reference] == [t['image_sha256'] for t in captured]
    result = dict(game=sources[0]['game'], seed=sources[0]['seed'], turns=149, drawn=600,
                  ordinary_command_s=clock(root, full[0]), recording_command_s=clock(root, full[1]),
                  recording=sources[1]['request_recording'], notebook=sources[0]['notebook_sha256'],
                  uncoded_request_bytes=sum(t['recorded_request']['bytes'] for t in captured))
    other = logs[-1]
    if board:
        index = next(i for i, (first, later) in enumerate(zip(captured, other, strict=True)) if move(first) != move(later))
        result['earlier_independent_command_s'] = clock(root, full[-1])
        result['earlier_replay'] = replay(root, 'board-replay', captured, other, index)
        result['same_notebook'] = replay(root, 'board-replay-self', captured, captured, notebook=DRIVER)
        stop = read(root / 'board-replay/comparison.json')['first_difference']
        assert (stop['frame'], stop['driver']['params']['x'], stop['comparison']['params']['x']) == (68, 473, 320)
        result['first_difference'] = stop
    else:
        if independent_earlier:
            assert [move(t) for t in other] == [move(t) for t in captured]
            result['earlier_independent_command_s'] = clock(root, full[-1])
        result['replays'] = [replay(root, f'maze-replay-{i}', captured, other) for i in (1, 2)]
        assert max(r['wall_seconds'] for r in result['replays']) <= .5 * result['ordinary_command_s']
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--board', action='store_true')
    parser.add_argument('--independent-earlier', action='store_true')
    args = parser.parse_args()
    print(json.dumps(study(args.root, args.board, args.independent_earlier), indent=2))
