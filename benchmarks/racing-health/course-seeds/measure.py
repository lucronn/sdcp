"""Compare photographed obstacles, recorded commands and on-screen finishes independently."""
from argparse import ArgumentParser
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image
import polars as pl

from capture import NOTEBOOK, PACKAGE, RUNS
from practice_racing_course import STOCK_SHA, STOCK_SEED

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_bytes())


def orange_boxes(path):
    # Native 640-square pictures contain a centered 512-square game. Inspect the
    # upper road, away from the driver's car and the score display.
    with Image.open(path) as im:
        assert im.size == (640, 640)
        rgb = np.asarray(im.convert('RGB').crop((64, 112, 576, 352)))
    red, green, blue = rgb.transpose(2, 0, 1)
    mask = (red > 220) & (green > 95) & (green < 193) & (blue < 75)
    boxes = []
    for left,top,right,bottom,area in components(mask):
        w, h = right-left, bottom-top
        if 7 <= w <= 70 and 7 <= h <= 70 and 0 < left and right < 512 and 0 < top and bottom < 240 and area >= .7*w*h:
            boxes.append([left+64, top+112, right+64, bottom+112])
    return sorted(boxes)


def components(mask, diagonal=False):
    ys, xs = np.nonzero(mask)
    remaining = set(zip(xs.tolist(), ys.tolist()))
    directions = [(1,0),(-1,0),(0,1),(0,-1)]
    if diagonal:
        directions += [(1,1),(1,-1),(-1,1),(-1,-1)]
    while remaining:
        stack, component = [remaining.pop()], []
        while stack:
            x, y = stack.pop()
            component.append((x, y))
            for dx,dy in directions:
                other = x+dx, y+dy
                if other in remaining:
                    remaining.remove(other)
                    stack.append(other)
        x, y = zip(*component)
        yield min(x), min(y), max(x)+1, max(y)+1, len(x)


def different(a, b):
    for x, y in ((a,b),(b,a)):
        for box in x:
            if not any(max(abs(i-j) for i,j in zip(box,other)) <= 6 for other in y):
                return True
    return False


def inspect(path, course_seed):
    from agent import track_image
    from race_score import read_race_score

    receipt = read(path/'practice.json')
    game, = read(path/'gga_run_details.json')['per_game_results']
    row, = pl.read_parquet(path/'submission.parquet').to_dicts()
    assert row == receipt['gateway_row'] and row['game_id'] == game['game_id'] == 'off_line'
    assert receipt['notebook_sha256']==NOTEBOOK and game['seed']==receipt['seed'] and game['score']==receipt['raw_score']
    layout = receipt.get('practice_racing_layout')
    normalized = receipt['practice_reference']['comparisons']['observed']
    if course_seed is None:
        assert layout is None and normalized['normalized'] is not None
    else:
        assert layout['seed']==course_seed and layout['stock_seed']==STOCK_SEED and layout['stock_script_sha256']==STOCK_SHA
        assert normalized['normalized'] is None and normalized['unavailable']=='custom_racing_course'
    turns = [json.loads(line) for line in (path/'turns.jsonl').read_bytes().splitlines()]
    assert len(turns)==game['steps']==receipt['steps']
    ledger={t['frame']:t for t in turns}
    boxes={}
    for photo in sorted((path/'opening').glob('*.jpg')):
        frame=int(photo.stem)
        assert ledger[frame]['image_sha256']==sha256(photo.read_bytes()).hexdigest()
        if 12 <= frame <= 120:
            boxes[frame]=orange_boxes(photo)
    final=(path/'last-hud.jpg').read_bytes()
    screen,score=read_race_score(track_image(final))
    assert (screen,score)==('racing',receipt['racing']['ongoing_score'])
    assert sha256(final).hexdigest()==turns[-1]['image_sha256'] and score==turns[-1]['race_score']
    complete=(game['status']=='ok' and game['elapsed_s']==30 and game['picture_stats']['drawn']==600 and
              game['cadence_stats']['replies']==149 and list(ledger)==list(range(4,600,4)) and
              not any((game['action_errors'],game['dropped'],game['cadence_stats']['refused'],
                       game['render_stats']['input_timeouts'],receipt['agent_errors'],receipt['wall_capped_s'])))
    return dict(score=score,final_jpeg=sha256(final).hexdigest(),gateway_seed=game['seed'],course=layout,
                turns=len(turns),drawn=game['picture_stats']['drawn'],complete=complete,
                game_overs=len(receipt['racing']['completed_scores']),raw=game['score'],saved=row['score'],
                opening_layout=(receipt.get('racing_opening') or {}).get('layout_sha256')), boxes, turns


def measure(root):
    capture=read(root/'capture.json')
    assert capture['system']=='Linux' and capture['arch']=='x86_64' and capture['verified_files']==102
    assert capture['package']==PACKAGE and capture['notebook']==NOTEBOOK and capture['sequence']==[list(x) for x in RUNS]
    races, shapes, turns = {}, {}, {}
    for name, seed in RUNS:
        races[name], shapes[name], turns[name]=inspect(root/name,seed)
    differences={}
    for a,b in combinations(('stock','layout-a','layout-b'),2):
        common=sorted(shapes[a].keys() & shapes[b].keys())
        witnesses=[t for t in common if different(shapes[a][t],shapes[b][t])]
        differences[a+' vs '+b]=dict(compared=len(common),different=len(witnesses),frames=witnesses)
    a,b=turns['layout-a'],turns['repeat-a']
    repeated=dict(equal_geometry=shapes['layout-a']==shapes['repeat-a'], matched_controls=sum(
        (x['frame'],x['tool'],x['params'])==(y['frame'],y['tool'],y['params']) for x,y in zip(a,b)),
        matched_decision_jpegs=sum(x['image_sha256']==y['image_sha256'] for x,y in zip(a,b)),
        equal_finish=races['layout-a']['score']==races['repeat-a']['score'])
    passed=(all(x['complete'] for x in races.values()) and len({x['gateway_seed'] for x in races.values()})==1
            and all(x['different']>=2 for x in differences.values()) and repeated['equal_geometry']
            and repeated['matched_controls']==149 and repeated['equal_finish'])
    return dict(races=races,differences=differences,repeat=repeated,qualified=passed)


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('races',type=Path)
    p.add_argument('source',type=Path)
    args=p.parse_args()
    sys.path.insert(0,str(args.source.resolve()))
    print(json.dumps(measure(args.races),indent=2))
