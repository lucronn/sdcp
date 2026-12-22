"""Identify which pictured scoreboard counter changed after each round."""
from argparse import ArgumentParser
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageOps
from score import HERE, board_layout, read, representatives


def masks(file,layout):
    xs,y=layout['score_x'],layout['score_y']
    readings=[]
    with Image.open(file) as image:
        for x in xs:
            patch=image.crop((x-32,y-14,x+32,y+15)).convert('L')
            low,high=patch.getextrema()
            if high-low<20:
                raise ValueError(f'No legible score at {x}, {y}')
            ink=patch.point([255 if v<(low+high)/2 else 0 for v in range(256)])
            bounds=ink.getbbox()
            if not bounds or not (5<=bounds[2]-bounds[0]<=54 and 8<=bounds[3]-bounds[1]<=26):
                raise ValueError(f'Uncertain digit outline in {file.name}')
            normalized=ink.crop(bounds).resize((32,28),Image.Resampling.BOX).point([0]*101+[255]*155)
            readings.append(int.from_bytes(normalized.convert('1').tobytes(),'big'))
    return readings


def difference(a,b):
    return (a ^ b).bit_count() / (a | b).bit_count()


def stroke_difference(a,b):
    # Allow the digit outline to move by two normalized pixels (about one source pixel).
    # Count only ink with no nearby ink in the other crop.
    def expanded(mask):
        glyph=Image.frombytes('1',(32,28),mask.to_bytes(112,'big')).convert('L')
        return int.from_bytes(glyph.filter(ImageFilter.MaxFilter(5)).convert('1').tobytes(),'big')
    outside=(a & ~expanded(b)).bit_count() + (b & ~expanded(a)).bit_count()
    return outside/(a|b).bit_count()


def enclosed_ink_space(mask):
    # A 6 closes the open left edge of a 5. Their strokes can otherwise lie close together.
    glyph = Image.frombytes('1', (32,28), mask.to_bytes(112,'big')).convert('L')
    padded = ImageOps.expand(glyph, border=1, fill=0)
    ImageDraw.floodfill(padded, (0,0), 255)
    return padded.histogram()[0]


def verify(root,study):
    config=read(study/'cases.json')['cases']
    reviewed=read(study/'standings.json')
    geometry_file=study/'layout-readings.json'
    layout=read(geometry_file if geometry_file.is_file() else study/'score-crops.json')
    output={}
    for case,settings in config.items():
        geometry=layout[case]
        for role in settings['order']:
            name=case+'-'+role
            path=root/name
            panels,blanks=representatives(path,board_layout(study,name))
            assert len(panels)==len(reviewed[name])
            record=[]
            if panels:
                frames=read(path/'pictures.json')
                first=next(key for f in frames for t,key in f['recent'] if t==blanks[0])
                previous=masks(path/'pictures'/(first+'.jpg'),geometry)
                assert all(stroke_difference(previous[0],x)<.035 for x in previous[1:]), 'Initial digits differ'
                score=[0,0,0]
                for panel,annotation in zip(panels,reviewed[name],strict=True):
                    assert panel['picture']==annotation['picture']
                    current=masks(path/'pictures'/(panel['picture']+'.jpg'),geometry)
                    diffs=[difference(a,b) for a,b in zip(previous,current,strict=True)]
                    changed=sorted(range(3),key=diffs.__getitem__,reverse=True)
                    top,second,_=changed
                    strokes=[stroke_difference(a,b) for a,b in zip(previous,current,strict=True)]
                    unchanged=max(strokes[i] for i in range(3) if i!=top)
                    displaced = strokes[top]>=.055 and strokes[top]>=3*unchanged
                    old_hole, new_hole = sorted((enclosed_ink_space(previous[top]), enclosed_ink_space(current[top])))
                    closed_loop = old_hole==0 and new_hole>=48
                    if (diffs[top]<.10 or diffs[top]<3*diffs[second] or unchanged>.035
                            or not (displaced or closed_loop)):
                        raise ValueError(f'Ambiguous scoreboard change in {name}, {panel["seconds"]} seconds: {diffs}')
                    score[top]+=1
                    assert score==annotation['score'],f'Camera counters disagree in {name}: {score}'
                    record.append(dict(seconds=panel['seconds'],score=score.copy(),
                                       differences=[round(d,4) for d in diffs],picture=panel['picture']))
                    previous=current
            output[name]=record
    return output


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('originals',type=Path)
    cli.add_argument('--study',type=Path,default=HERE)
    args=cli.parse_args()
    print(json.dumps(verify(args.originals,args.study),indent=2))
