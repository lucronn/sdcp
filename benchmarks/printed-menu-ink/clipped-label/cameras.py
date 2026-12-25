"""Generate the next independent panel after freezing the crop change."""
from pathlib import Path
from hashlib import sha256
from html import escape
import json
import sys
from zipfile import ZipFile, ZIP_DEFLATED
from playwright.sync_api import sync_playwright

PAIRS=(
    ("Group Stage","Group Space"),("Align Type","Assign Type"),("Page Wrap","Page Warp"),("Swap Image","Swap Imago"),
    ("Merge Tags","Merge Tabs"),("Jump Ahead","Jump Aside"),("Apply Stamp","Apply Stump"),("Grey Paper","Grey Taper"),
    ("Toggle Pins","Toggle Pits"),("Tidy Shape","Tidy Shade"),("Copy Style","Copy Stile"),("Pick Glyph","Pick Graph"),
    ("Snap Guide","Snap Glide"),("Open Tray","Open Trap"),("Load Sample","Load Simple"),("Play Scene","Play Screen"),
)


def generate(dest):
    cases=[]
    with sync_playwright() as pw, ZipFile(dest/"pictures.zip","w",compression=ZIP_DEFLATED) as photos:
        browser=pw.chromium.launch(channel="chrome")
        page=browser.new_page(viewport={"width":944,"height":626},device_scale_factor=1)
        for i in range(32):
            wanted,other=PAIRS[i%16]
            target=(i%2 if i<16 else None)
            if i<16:
                labels=(wanted,other) if target==0 else (other,wanted)
            elif i<24:
                labels=(wanted,wanted)
            else:
                labels=(other,wanted+"s")
            w,h=(218+(i%3)*8,44+(i%4)*2)
            pos=[(53+i%5*5,109+i%7*3),(485+i%4*7,283+i%6*5)]
            if i%3==1:
                pos.reverse()
            font=("Tahoma","Georgia","Arial","Times New Roman")[i%4]
            size=(21,23,24,22,25)[i%5]
            fg,bg=(("#eee7df","#293848"),("#273843","#efe8db"))[(i//3)%2]
            buttons="".join(f'<button style="left:{x}px;top:{y}px">{escape(word)}</button>' for word,(x,y) in zip(labels,pos))
            page.set_content(f'<style>body{{background:#637c80}}button{{position:absolute;width:{w}px;height:{h}px;'
                             f'color:{fg};background:{bg};border:1px solid #ababab;border-radius:4px;font:400 {size}px "{font}"}}</style>'+buttons)
            jpg=page.screenshot(type="jpeg",quality=(83,89,94)[i%3])
            key=sha256(jpg).hexdigest();photos.writestr(key+".jpg",jpg)
            cases.append(dict(camera=key,requested=wanted,labels=labels,expected=target,font=font,size=[944,626],
                              boxes=[[x,y,x+w,y+h] for x,y in pos]))
        browser.close()
    (dest/"panel.json").write_text(json.dumps(dict(cases=cases),indent=2)+"\n")


if __name__=="__main__":
    generate(Path(sys.argv[1]).resolve())
