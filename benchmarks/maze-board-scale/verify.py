"""Re-read public maze pictures with full and half JPEG decoding. Requires Pillow."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

from PIL import Image, ImageChops

HERE = Path(__file__).resolve().parent

def mask(channel, threshold):
    return channel.point([255 if value > threshold else 0 for value in range(256)])

def board_cells(jpeg, divisor):
    with Image.open(BytesIO(jpeg)) as source:
        width, height = source.size
        assert (width, height) == (1600,1000)
        if divisor == 2:
            source.draft('RGB',(width//2,height//2))
        assert source.size == (width//divisor,height//divisor)
        tile = min(height/22,width/30)
        left, top = (width-30*tile)/2, (height-20*tile)/2
        box = tuple(x/divisor for x in (left,top,left+30*tile,top+20*tile))
        board = source.resize((720,480),Image.Resampling.BILINEAR,box=box)
    red,green,blue = board.split()
    gb = ImageChops.subtract(green,blue)
    br = ImageChops.subtract(blue,red)
    rg = ImageChops.subtract(red,green)
    both = ImageChops.darker
    layers = (both(mask(red,140),mask(gb,65)),both(mask(rg,45),mask(gb,35)),
              both(mask(red,133),mask(br,10)),both(mask(green,63),mask(br,21)),mask(blue,30),
              both(mask(rg,33),mask(ImageChops.subtract(blue,green),10)))
    yellow,battery,stairs,wall,floor,flower = (
        layer.resize((30,20),Image.Resampling.BOX).tobytes() for layer in layers)
    eligible = sorted(((v,i) for i,v in enumerate(yellow) if v>=8 and battery[i]<12),reverse=True)
    player = None
    if eligible and (len(eligible)==1 or eligible[0][0]>=1.5*eligible[1][0]):
        player = eligible[0][1]
    cells = []
    for i in range(600):
        if i==player: cell='@'
        elif flower[i]>=12: cell='f'
        elif battery[i]>13: cell='b'
        elif stairs[i]>23: cell='>'
        elif wall[i]>65 or floor[i]<=170: cell='#'
        else: cell='.'
        cells.append(cell)
    return ''.join(cells)

def main():
    study=json.loads((HERE/'results.json').read_text())
    assert not study['optical_pass'] and len(study['groups'])==3
    verified=pictures_with_changes=0
    unique=set()
    for group,m in study['groups'].items():
        receipts=m['receipts']
        assert len(receipts)==m['frames'] and len({r['sha256'] for r in receipts})==m['unique']
        assert sum(r['cells_changed'] for r in receipts)==m['cell_changes']
        assert sum(r['cells_changed']>0 for r in receipts)==m['pictures_with_cell_changes']
        assert not any(r['hud_changed'] for r in receipts)
        first=m['first_difference']
        for row in receipts:
            digest=row['sha256']
            if group=='development':
                path=HERE/'opening'/f"{digest}.jpg"
                if not path.exists():
                    assert row['cells_changed']==0
                    continue
            else:
                path=HERE.parent/'fresh-maze'/group/'pictures'/f"{digest}.jpg"
            pic=path.read_bytes()
            assert sha256(pic).hexdigest()==digest
            a,b=(board_cells(pic,scale) for scale in (1,2))
            changes=sum(x!=y for x,y in zip(a,b))
            assert changes==row['cells_changed'], (group,row['frame'],changes)
            if first['frame']==row['frame']:
                assert a==first['original_board'] and b==first['half_board']
            verified+=1
            pictures_with_changes+=bool(changes)
            unique.add(digest)
    assert pictures_with_changes==8
    print(f'Read {verified} original pictures ({len(unique)} distinct). Reproduced all {pictures_with_changes} disagreements.')

if __name__=='__main__':
    main()
