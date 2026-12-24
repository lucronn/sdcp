"""Read new printed labels from normal Chromium buttons and independently check the hit."""
from argparse import ArgumentParser
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
# Word, visible labels, target index, face theme, native font size, JPEG quality.
CASES=(
    ("Garden Mode",("Garden Mode","Harbor Mode"),0,"light",20,88),
    ("Garden Mode",("Harbor Mode","Garden Mode"),1,"dark",20,88),
    ("Solar Mode",("Night Mode","Solar Mode"),1,"light",17,82),
    ("Night Mode",("Night Mode","Solar Mode"),0,"dark",24,84),
    ("Open Field Mode",("Quiet Lake Mode","Open Field Mode"),1,"dark",19,86),
    ("Quiet Lake Mode",("Quiet Lake Mode","Open Field Mode"),0,"light",23,80),
    ("Garden Mode",("Garden Mode","Garden Mode"),None,"light",20,88),
    ("Hard Mode",("Herd Mode","Hand Mode"),None,"dark",20,87),
    ("Solar Mode",("SolarMode","Hollow Mode"),None,"light",18,88),
)


def capture(root):
    from playwright.sync_api import sync_playwright
    root.mkdir(parents=True)
    cases=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch()
        page=browser.new_page(viewport={"width":998,"height":640},device_scale_factor=1)
        for i,(requested,words,hit,theme,size,quality) in enumerate(CASES):
            boxes=[(66+i*9,125+i%3*11),(581-i*7,302-i%4*10)]
            face,ink=("#ebede5","#302a36") if theme=="light" else ("#343340","#f6eee0")
            controls="".join(f'<button style="left:{x}px;top:{y}px">{escape(word)}</button>'
                             for (x,y),word in zip(boxes,words))
            page.set_content(f'<style>body{{background:#547185}}button{{position:absolute;width:232px;height:51px;'
                             f'border:1px solid #aab5bd;border-radius:5px;background:{face};color:{ink};'
                             f'font:400 {size}px Arial,sans-serif}}</style>'+controls)
            jpeg=page.screenshot(type="jpeg",quality=quality)
            key=sha256(jpeg).hexdigest()
            (root/(key+".jpg")).write_bytes(jpeg)
            cases.append(dict(camera=key,requested=requested,labels=words,expected=hit,
                              boxes=[[x,y,x+232,y+51] for x,y in boxes],size=[998,640]))
        browser.close()
    return cases


def read_cards(package,root):
    sys.path.insert(0,str(package/"installed"))
    from agent import pictured_mode_start
    cases=json.loads((root/"cases.json").read_bytes())
    measured=[]
    for c in cases:
        jpeg=(root/(c["camera"]+".jpg")).read_bytes()
        assert sha256(jpeg).hexdigest()==c["camera"]
        result=pictured_mode_start(jpeg,c["requested"])
        hits=[]
        if result is not None:
            x,y=[value*dim for value,dim in zip(result,c["size"])]
            hits=[i for i,(l,t,r,b) in enumerate(c["boxes"]) if l<=x<r and t<=y<b]
        success=result is None if c["expected"] is None else hits==[c["expected"]]
        measured.append(dict(point=result,correct=success))
    return measured


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("root",type=Path)
    cli.add_argument("--capture",action="store_true")
    cli.add_argument("--package",type=Path)
    cli.add_argument("--output",type=Path)
    a=cli.parse_args()
    if a.capture:
        results=capture(a.root)
        (a.root/"cases.json").write_text(json.dumps(results,indent=2)+"\n")
    else:
        results=read_cards(a.package,a.root)
        a.output.write_text(json.dumps(results,indent=2)+"\n")
        print(sum(r["correct"] for r in results),"of",len(results))
