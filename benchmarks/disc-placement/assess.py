"""Check original practice receipts and count discs independently on the reviewed screens."""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from statistics import median
import json
import sys

from PIL import Image

HERE = Path(__file__).resolve().parent
GAMES = {
    'development': {'release':'before', 'trial':'after'},
    'transfer': {'release':'transfer-release', 'trial':'transfer-trial'},
    'full_window': {'release':'full-release', 'trial':'full-trial'},
    'adjusted_full': {'trial':'window-trial'},
    'adjusted_cropped': {'trial':'window-cropped'},
}
# From the original camera stills. These values are used only for review.
GRIDS = {'development':(242,100,52), 'transfer':(9,9,100), 'full_window':(100,9,100)}


GRIDS.update(adjusted_full=GRIDS['full_window'],adjusted_cropped=GRIDS['transfer'])


def read(p):
    return json.loads(p.read_bytes())


def cells(raw, rect):
    image = Image.open(BytesIO(raw)).convert('RGB')
    left, top, pitch = rect
    board = []
    for i in range(64):
        r, c = divmod(i, 8)
        x, y = round(left+(c+.5)*pitch), round(top+(r+.5)*pitch)
        if x >= image.width or y >= image.height:
            board.append('?')
            continue
        offsets = [(0,0),(-4,0),(4,0),(0,-4),(0,4)]
        colors = [image.getpixel((x+dx,y+dy)) for dx,dy in offsets]
        hi = median(max(rgb) for rgb in colors)
        lo = median(min(rgb) for rgb in colors)
        if hi <= 98 and hi-lo < 45:
            board.append('B')
        elif lo >= 160 and hi-lo < 55:
            board.append('W')
        elif all(g-r>45 and g-b>45 for r,g,b in colors):
            board.append('.')
        else:
            board.append('?')
    return ''.join(board)


def moves(board, own):
    other = 'B' if own=='W' else 'W'
    found = {}
    for i,ch in enumerate(board):
        if ch!='.':
            continue
        flip = []
        for dx in (-1,0,1):
            for dy in (-1,0,1):
                if dx==dy==0:
                    continue
                x,y=i%8+dx,i//8+dy
                line=[]
                while 0<=x<8 and 0<=y<8 and board[y*8+x]==other:
                    line.append(y*8+x)
                    x,y=x+dx,y+dy
                if 0<=x<8 and 0<=y<8 and board[y*8+x]==own:
                    flip.extend(line)
        if flip:
            after=list(board)
            for pos in [i]+flip:
                after[pos]=own
            found[i]=''.join(after)
    return found


def assess(root, name, role):
    folder=root/GAMES[name][role]
    study = HERE / 'window' if name.startswith('adjusted_') else HERE
    ids=read(study/'builds.json')[role]
    return assess_run(folder,ids,GRIDS[name])


def assess_run(folder, ids, rect):
    receipt=read(folder/'practice.json')
    official,=read(folder/'gga_run_details.json')['per_game_results']
    packets=read(folder/'pictures.json')
    turns=[json.loads(row) for row in (folder/'turns.jsonl').read_bytes().splitlines()]
    assert (receipt['notebook_sha256'],receipt['source_sha256'])==(ids['notebook'],ids['agent'])
    assert len(turns)==len(packets)==official['steps']
    @lru_cache(maxsize=300)
    def read_camera(key):
        data=(folder/'pictures'/(key+'.jpg')).read_bytes()
        assert sha256(data).hexdigest()==key
        return cells(data,rect)
    black_clicks = []
    history = []
    unique_frames={}
    for pkt,turn in zip(packets,turns,strict=True):
        assert pkt['image']==turn['image_sha256'] and pkt['frame']==turn['frame']
        for seconds,key in pkt['recent']:
            frame=round(seconds*turn['fps'])
            if frame in unique_frames:
                assert unique_frames[frame]==key
            unique_frames[frame]=key
        position=read_camera(pkt['image'])
        if turn['tool']=='click':
            x,y=turn['params']['x'],turn['params']['y']
            c,r=int((x-rect[0])//rect[2]),int((y-rect[1])//rect[2])
            sq=8*r+c if 0<=c<8 and 0<=r<8 else None
            legal=sq in moves(position,'B') if '?' not in position else None
            black_clicks.append(dict(frame=pkt['frame'],cell=sq,legal=legal))
    for frame,key in sorted(unique_frames.items()):
        board=read_camera(key)
        if not history or board!=history[-1]['board']:
            history.append(dict(frame=frame,board=board,image=key))
    assert history
    first,last=history[0],history[-1]
    verified = []
    confirmed = []
    unresolved = []
    board,side=first['board'],'B'
    last_click=-1
    for snap in history[1:]:
        if snap['board']==board:
            continue
        observed=snap['board']
        additions={i for i in range(64) if board[i]=='.' and observed[i] in 'BW'}
        if '?' in board+observed or not 0<len(additions)<=3:
            unresolved.append(snap['frame'])
            continue
        def paths(position,turn,remaining,previous):
            if not remaining:
                if position==observed:
                    yield [],turn,previous
                return
            other='W' if turn=='B' else 'B'
            options=moves(position,turn)
            if not options:
                if moves(position,other):
                    yield from paths(position,other,remaining,previous)
                return
            for i in sorted(remaining & options.keys()):
                event=None
                if turn=='B':
                    event=next((c for c in black_clicks if c['cell']==i
                               and previous<c['frame']<snap['frame'] and c['legal']),None)
                    if event is None:
                        continue
                for tail,end,last_event in paths(options[i],other,remaining-{i},event['frame'] if event else previous):
                    yield [(turn,i,event)]+tail,end,last_event
        choices=list(paths(board,side,additions,last_click))
        if len(choices)!=1:
            unresolved.append(snap['frame'])
            continue
        path,side,last_click=choices[0]
        for who,cell,click in path:
            verified.append(dict(side=who,cell=cell,pictured_frame=snap['frame']))
            if click:
                confirmed.append(click['frame'])
        board=observed
    complete_board='?' not in last['board']
    terminal=complete_board and board==last['board'] and not (moves(last['board'],'B') or moves(last['board'],'W'))
    render=official['render_stats']
    score=dict(black=last['board'].count('B'),white=last['board'].count('W'))
    return dict(notebook=ids['notebook'],seed=official['seed'],seconds=official['elapsed_s'],
                turns=len(turns),expected_turns=299,frames=len(unique_frames),expected_frames=1196,
                tools=dict(Counter(t['tool'] for t in turns)),errors=official['action_errors'],
                dropped=official['dropped'],refused=official['cadence_stats']['refused'],
                relaunches=official['cadence_stats']['relaunches'],relaunch_reasons=render['relaunch_reasons'],
                distinct_decision_images=len({r['image'] for r in packets}),
                pictured_positions=len(history),last_visible_count=score,
                unseen_or_uncertain_cells=last['board'].count('?'),terminal=terminal,
                completed_winner=('Black' if score['black']>score['white'] else 'White' if score['white']>score['black'] else 'draw') if terminal else None,
                black_clicks=black_clicks,visibly_confirmed_clicks=confirmed,
                following_acknowledgments=sum(bool(t['previous'].get('ok')) for t in turns[1:]),
                verified_moves=verified,unreconciled_frames=unresolved,first=first,last=last)


if __name__=='__main__':
    root,output=map(Path,sys.argv[1:])
    rows={name:{role:assess(root,name,role) for role in pair} for name,pair in GAMES.items()}
    output.write_text(json.dumps(rows,indent=2)+'\n')
