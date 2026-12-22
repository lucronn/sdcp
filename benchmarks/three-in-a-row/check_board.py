"""Check the organizer's receipts against independent transcriptions of the original camera."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
LINES = ((0,1,2),(3,4,5),(6,7,8),(0,3,6),(1,4,7),(2,5,8),(0,4,8),(2,4,6))


def read(path):
    return json.loads(path.read_bytes())


def check(root):
    study = read(HERE / 'judgments.json')
    builds = read(HERE / 'builds.json')
    assert set(study) == {'wide-offline-release','wide-player-1','narrow-release','narrow-trial'}
    results = {}
    for name, case in study.items():
        p = root / name
        frames = read(p/'pictures.json')
        turns = [json.loads(s) for s in (p/'turns.jsonl').read_bytes().splitlines()]
        run = read(p/'gga_run_details.json')['per_game_results'][0]
        practice = read(p/'practice.json')
        cadence = run['cadence_stats']
        assert practice['notebook_sha256'] == builds[case['role']]['notebook']
        assert not {'game_id','title','genre'}.intersection(frames[0]['info'])
        assert run['status'] == 'ok' and run['elapsed_s'] == 20
        assert not run['action_errors'] and not run['dropped'] and not run['render_stats']['input_timeouts']
        assert not any(cadence[k] for k in ('refused','dropped','replaced','reloads','relaunches'))
        assert run['picture_stats']['drawn'] == 400
        assert len(frames) == len(turns) == cadence['replies'] == 99
        for i, (frame, action) in enumerate(zip(frames, turns, strict=True)):
            assert frame['frame'] == action['frame'] == 4*(i+1) and action['image_sha256'] == frame['image']
            assert len(frame['recent']) == 4
            for _, key in frame['recent']:
                assert sha256((p/'pictures'/(key+'.jpg')).read_bytes()).hexdigest() == key
            if i:
                ack = action['previous']
                assert ack['ok'] is True and ack['tool'] == turns[i-1]['tool']
                assert not any(ack.get(k) for k in ('error','dropped','replaced','notice'))
        clicks = [r for r in turns if r['tool'] == 'click']
        assert all(r['tool'] in ('skip','click') for r in turns)
        assert len(turns)-len(clicks) == cadence['skipped']
        last = case['result_image']
        # The two confirming observations were manually reviewed against the game's score panel.
        assert all(frame['image'] == last for frame in frames[-2:])
        if case['role'] == 'release':
            assert not clicks and all(frame['image'] == last for frame in frames)
            result = dict(outcome='setup menu', moves=0)
        else:
            history = case['before_moves']
            assert len(clicks) == len(history)+1
            previous = '.'*9
            for click, item in zip(clicks[1:], history, strict=True):
                board, cell = item['board'], item['selected_cell']
                assert click['image_sha256'] == item['image'] and board[cell] == '.'
                assert all(a == '.' or a == b for a,b in zip(previous, board, strict=True))
                assert board.count('X') == previous.count('X') == board.count('O')
                assert not any(all(board[i] == mark for i in line) for mark in 'XO' for line in LINES)
                xs, ys = case['cell_centers']
                assert abs(click['params']['x']-xs[cell%3]) < 8 and abs(click['params']['y']-ys[cell//3]) < 8
                previous = board[:cell] + 'X' + board[cell+1:]
            assert all(previous[i] == 'X' for i in case['winning_cells']) and tuple(case['winning_cells']) in LINES
            assert case['pictured_score'] == [1,0,0]
            result = dict(outcome='X won',moves=len(history),winning_cells=case['winning_cells'],
                          winning_click_s=clicks[-1]['seconds'])
        results[name] = dict(**result, scheduled=99, replies=cadence['replies'], pictures_drawn=400,
                             final_picture=last)
    return results


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('originals', type=Path)
    args=cli.parse_args()
    print(json.dumps(check(args.originals), indent=2))
