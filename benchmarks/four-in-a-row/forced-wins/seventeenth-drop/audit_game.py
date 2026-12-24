"""Reopen four original camera rounds and locate the first different decision."""
from pathlib import Path
import argparse
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from live import check
from review import review


def witness(root, require_all_turns=False):
    games = check(root, HERE, require_all_turns=require_all_turns)
    assert [games['development'][k]['result'] for k in ('release', 'trial')] == ['tie', 'player win']
    assert all(game['result'] == 'player win' for game in games['transfer'].values())
    roles = ('release', 'trial')
    folders = [root / ('development-' + role) for role in roles]
    turns = [[json.loads(line) for line in (folder / 'turns.jsonl').read_bytes().splitlines()] for folder in folders]
    boards = [review(folder, 'development') for folder in folders]
    for previous, revised in zip(*turns, strict=True):
        assert previous['frame'] == revised['frame'] and previous['image_sha256'] == revised['image_sha256']
        if (previous['tool'], previous['params']) != (revised['tool'], revised['params']):
            break
    else:
        raise ValueError('Both players chose the same controls')
    assert previous['tool'] == revised['tool'] == 'click'
    frame = previous['frame']
    before = [[move for move in board['moves'] if move['frame'] <= frame] for board in boards]
    assert before[0] == before[1] and len(before[0]) == 16
    actions = {}
    for role, turn, board in zip(roles, (previous, revised), boards, strict=True):
        move, = [m for m in board['moves'] if m.get('click_frame') == frame]
        click, = [c for c in board['clicks'] if c['frame'] == frame]
        assert click['used'] and click['accepted'] and click['column'] == move['column']
        actions[role] = dict(column=1 + move['column'], click=turn['params'], relay_ms=turn['relay_ms'],
                             visible_frame=move['frame'], visible_picture=move['picture'])
    assert (actions['release']['column'], actions['trial']['column']) == (2, 5)
    complete = all(game['turns'] == 149 for pair in games.values() for game in pair.values())
    return dict(all_scheduled_turns=complete, games=games, change=dict(drop=17, frame=frame, seconds=frame/20, picture=previous['image_sha256'],
                                         actions=actions, winning_cells=boards[1]['winning_cells']))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('originals', type=Path)
    cli.add_argument('report', type=Path)
    cli.add_argument('--qualify', action='store_true', help='Require all 149 scheduled turns in every game')
    args = cli.parse_args()
    result = witness(args.originals, args.qualify)
    args.report.write_text(json.dumps(result, indent=2) + '\n')
    print(result['change'])
