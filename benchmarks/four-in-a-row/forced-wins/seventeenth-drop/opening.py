"""Read the first action and the organizer's timing receipt in the second opponent's games."""
from pathlib import Path
import argparse
import json


def opening(root):
    result = {}
    for role in ('release', 'trial'):
        path = root / ('transfer-' + role)
        practice = json.loads((path / 'practice.json').read_bytes())
        turns = [json.loads(line) for line in (path / 'turns.jsonl').read_bytes().splitlines()]
        first = turns[0]
        assert first['tool'] == 'click' and first['frame'] == 4
        assert turns[1]['previous']['ok'] and turns[1]['previous']['tool'] == 'click'
        grid = practice['decision_grid']
        result[role] = dict(reply_ms=first['relay_ms'], next_turn_frame=turns[1]['frame'],
                            total_replies=len(turns), gaps=grid['gap_receipts'])
    return result


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('first', type=Path)
    cli.add_argument('repeat', type=Path)
    cli.add_argument('output', type=Path)
    args = cli.parse_args()
    result = {key: opening(path) for key, path in [('first',args.first),('repeat',args.repeat)]}
    args.output.write_text(json.dumps(result, indent=2) + '\n')
