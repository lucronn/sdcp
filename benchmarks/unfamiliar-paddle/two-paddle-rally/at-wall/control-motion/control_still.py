"""Render both sides of the two acknowledged moves behind one actual correction."""
from argparse import ArgumentParser
import json
from pathlib import Path
from PIL import Image,ImageDraw
from film_motion import font,jpeg,INK,PAPER,GREEN


def render(folder,scorecard,out):
    m=json.loads(scorecard.read_bytes())
    flip=m["corrections"][0]
    page=Image.new("RGB",(1110,708),PAPER)
    d=ImageDraw.Draw(page)
    d.text((28,19),"Which paddle did the key move?",font=font(37,True),fill=INK)
    d.text((30,78),"The player compared both paddles after two acknowledged keys.",font=font(22),fill=INK)
    for x,title in ((256,"Left paddle"),(698,"Right paddle")):
        d.text((x,132),title,font=font(23,True),fill=INK)
        d.text((x,169),"Before",font=font(18),fill=INK)
        d.text((x+180,169),"After",font=font(18),fill=INK)
    for idx,e in enumerate(flip["evidence"]):
        y=203+idx*201
        first,last=e["pictures"][0],e["pictures"][-1]
        keys=[first["jpeg"],last["jpeg"]]
        imgs=[jpeg(folder,k) for k in keys]
        dx,dy=(imgs[0].width-800)//2,(imgs[0].height-600)//2
        d.text((30,y+22),e["key"],font=font(30,True),fill=INK)
        d.text((30,y+73),f'{e["acknowledged"]/20:.2f}–{e["confirmed"]/20:.2f} s',font=font(18),fill=INK)
        for side,(left,column) in enumerate(((256,63),(698,736))):
            center=round((first["centers"][side]+last["centers"][side])/2)+dy
            h=146
            top=min(max(0,center-h//2),imgs[0].height-h)
            crop=(dx+column-54,top,dx+column+54,top+h)
            for j,photo in enumerate(imgs):
                x=left+180*j
                piece=photo.crop(crop)
                page.paste(piece,(x,y))
                d.rectangle((x-1,y-1,x+piece.width,y+piece.height),outline="#aebcb1")
            delta=last["centers"][side]-first["centers"][side]
            text="Stayed still" if delta==0 else f'{abs(delta):g} px '+("down" if delta>0 else "up")
            d.text((left,y+h+9),text,font=font(19,True),fill=GREEN if delta else INK)
    d.line((29,616,1080,616),fill="#b7c5ba",width=2)
    d.text((30,641),f'At {flip["seconds"]:.2f} s the player changed its key assignments.',font=font(25,True),fill=GREEN)
    page.save(out)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for name in ("camera","scorecard","output"):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    render(a.camera,a.scorecard,a.output)
