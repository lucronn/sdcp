"""Draw the two reward schedules beside the original picture that produced them."""
from pathlib import Path
import json
from PIL import Image, ImageDraw, ImageFont

HERE=Path(__file__).resolve().parent


def font(size,bold=False):
    for name in ('/System/Library/Fonts/Supplemental/Arial'+(' Bold' if bold else '')+'.ttf',
                 'DejaVuSans'+('-Bold' if bold else '')+'.ttf'):
        try:return ImageFont.truetype(name,size)
        except OSError:pass
    return ImageFont.load_default()


def render():
    with Image.open(HERE/'diagnostic.jpg') as original:
        board=original.crop((64,64,576,576)).resize((352,352))
    frame=Image.new('RGB',(930,472),'#102029')
    pen=ImageDraw.Draw(frame)
    ivory='#edf2ef';grey='#b2c7c9';gold='#ffc75f'
    pen.text((24,17),'One blue square, fourteen planned rewards',font=font(31,True),fill=ivory)
    pen.text((25,61),'Off Line  /  original game picture at 3.6 seconds',font=font(19),fill=grey)
    x0,y0=25,101
    frame.paste(board,(x0,y0))
    left,top,right,bottom=122,28,130,35
    pen.rectangle((x0+left*352/256-4,y0+top*352/256-4,x0+right*352/256+4,y0+bottom*352/256+4),
                  outline='#814400',width=3)
    pen.text((409,113),'When the planner expects to collect it',font=font(23,True),fill=ivory)
    bx,unit=411,17
    for idx,role in enumerate(('installed','candidate')):
        schedule=json.loads((HERE/('archive-'+role+'.json')).read_bytes())['witness']['credited_ticks']
        y=176+idx*105
        pen.text((bx,y),('Installed player','Trial player')[idx],font=font(18,True),fill=ivory)
        pen.text((725,y),str(len(schedule))+' reward'+('s' if len(schedule)!=1 else ''),font=font(18,True),fill=gold)
        for t in range(1,27):
            l=bx+(t-1)*unit
            pen.rectangle((l,y+34,l+unit-4,y+55),fill=gold if t in schedule else '#38505b')
    for tick,label in ((1,'0.05 s'),(13,'0.65 s'),(26,'1.30 s')):
        x=bx+(tick-1)*unit
        pen.text((x-12 if tick!=1 else x,357),label,font=font(15),fill=grey)
    pen.text((410,408),'Gold marks a reward in the forecast.',font=font(18),fill=grey)
    frame.save(HERE/'refill.png')


if __name__=='__main__':render()
