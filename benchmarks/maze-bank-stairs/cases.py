"""Check both rules against the recorded decisions and two last-charge pickup receipts."""
import argparse
from hashlib import sha256
import gzip
import json
from pathlib import Path
import sys
import tarfile

HERE = Path(__file__).resolve().parent
REFERENCE = HERE.parent / 'maze-flower-on-battery-route'


def load_rows():
    with tarfile.open(REFERENCE / 'current-notebook/route-only/mac/2026-07-23-trial.tar.xz') as data:
        july = [json.loads(line) for line in data.extractfile('turns.jsonl')]
    april = json.loads(gzip.decompress((REFERENCE / '2026-04-24/run.json.gz').read_bytes()))['turns']
    return {'july':july, 'april':april}


def compare(agent, notebook):
    cells = json.loads(notebook.read_bytes())['cells']
    source, = [cell for cell in cells if cell['id'] == 'agent']
    assert ''.join(source['source'][1:]) == Path(agent.__file__).read_text()
    result = dict(notebook=sha256(notebook.read_bytes()).hexdigest(), games={})
    offsets = dict(zip(agent.DUNGEON_KEYS, (-30,30,-1,1), strict=True))
    for label, rows in load_rows().items():
        changes = []
        for row in rows:
            board, hud, key = row.get('maze_tiles') or '', row.get('hud') or {}, row['key']
            if (len(board) != 600 or board.count('@') != 1 or board.count('>') != 1 or key not in offsets
                    or hud.get('score') != hud['floor'] * hud['nutrients']):
                continue
            move = agent.bank_adjacent_stairs(board, board.index('@'), board.index('>'), hud['battery'], key)
            if move != key:
                changes.append(dict(frame=row['frame'], original=key, proposed=move, hud=hud))
        frame = 7304 if label == 'july' else 10440
        pos = next(i for i,row in enumerate(rows) if row['frame'] == frame)
        issued, receipt, settled = rows[pos:pos+3]
        before = issued['maze_tiles']
        battery = before.index('@') + offsets[issued['key']]
        assert before[battery] == 'b' and settled['maze_tiles'][battery] == '@'
        assert issued['hud']['floor'] == settled['hud']['floor'] and issued['hud']['nutrients'] == settled['hud']['nutrients']
        assert (issued['hud']['battery'],settled['hud']['battery']) == (1,6)
        ack = receipt['previous']
        assert ack['tool'] == issued['tool'] and ack['ok'] and not ack.get('error') and not ack.get('dropped')
        assert frame < ack['run_frame'] <= ack['received_frame'] <= receipt['frame']
        result['games'][label] = dict(eligible_changes=changes, pickup=dict(frame=frame,key=issued['key'],
                receipt_frame=receipt['frame'], settled_frame=settled['frame'], before_charge=1, after_charge=6))
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source','official','notebook'):
        parser.add_argument(name,type=Path)
    args = parser.parse_args()
    sys.path[:0] = [str(args.source.resolve()), str(args.official.resolve())]
    import agent
    print(json.dumps(compare(agent,args.notebook),indent=2))
