"""Lay out every detected result panel with its original scoreboard for transcription."""
from argparse import ArgumentParser
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps
from score import HERE, board_layout, read, representatives


def sheet(root, name, target, study=HERE):
    folder=root/name
    rows,_=representatives(folder,board_layout(study,name))
    if not rows:
        print(name, 'no pictured result')
        return
    width=400
    page=Image.new('RGB',(width*min(3,len(rows)),240*((len(rows)+2)//3)),'#edf1f3')
    draw=ImageDraw.Draw(page)
    for i,row in enumerate(rows):
        x=i%3*width
        y=i//3*240
        with Image.open(folder/'pictures'/(row['picture']+'.jpg')) as im:
            w,h=im.size
            area=(max(0,w//2-240),round(.35*h),min(w,w//2+240),round(.57*h))
            status=ImageOps.contain(im.crop(area),(width-8,117))
            area=(max(0,w//2-230),round(.79*h),min(w,w//2+230),round(.95*h))
            score=ImageOps.contain(im.crop(area),(width-8,88))
        page.paste(status,(x+(width-status.width)//2,y+25))
        page.paste(score,(x+(width-score.width)//2,y+145))
        draw.text((x+6,y+3),f"{name} / round {i+1} / {row['seconds']:.2f}s",fill='#172630',
                  font=ImageFont.load_default(size=15))
    page.save(target/(name+'.jpg'),quality=94)
    print(name,len(rows))


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('originals',type=Path)
    cli.add_argument('output',type=Path)
    cli.add_argument('--study',type=Path,default=HERE)
    args=cli.parse_args()
    args.output.mkdir(exist_ok=True,parents=True)
    for case,settings in read(args.study/'cases.json')['cases'].items():
        for role in settings['order']:
            sheet(args.originals,case+'-'+role,args.output,args.study)
