"""Price each pictured flower square from the entrance during the six-charge attempt."""
import json
from pathlib import Path
import sys
import tarfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'maze-exits'))
from maze_pixels import walking_distances


def measure():
    with tarfile.open(HERE/'july.tar.xz') as archive:
        rows = [json.loads(line) for line in archive.extractfile('turns.jsonl')]
    first = next(i for i,r in enumerate(rows) if (r.get('hud') or {}).get('floor') == 54)
    opening = rows[first]
    entrance = opening['maze_tiles'].index('@')
    moves = []
    for index in range(first,len(rows)-1):
        row, following = rows[index:index+2]
        if row.get('hud',{}).get('battery') == 0:
            depleted = row
            break
        if row['key'] not in ('ArrowUp','ArrowDown','ArrowLeft','ArrowRight'):
            continue
        assert row['hud']['floor'] == 54
        ack = following['previous']
        assert ack['tool'] == 'press_key' and ack['ok'] and not ack.get('error') and not ack.get('dropped')
        assert row['frame'] < ack['run_frame'] <= ack['received_frame'] <= following['frame']
        board = list(row['maze_tiles'])
        board[board.index('@')] = '.'
        assert board[entrance] == '.'
        board[entrance] = '@'
        moves.append(dict(turn=len(moves)+1,frame=row['frame'],key=row['key'],
                          from_entrance=walking_distances(board),pictured_charge=row['hud']['battery']))
    assert len(moves) == opening['hud']['battery'] and depleted['hud']['floor'] == 54
    return dict(opening=opening['hud'],moves=moves,depletion=depleted['hud'],
                first_frame=opening['frame'],last_frame=depleted['frame'])


if __name__ == '__main__':
    print(json.dumps(measure(),indent=2))
