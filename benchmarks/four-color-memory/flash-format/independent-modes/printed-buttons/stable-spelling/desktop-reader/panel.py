"""A fresh 24-screen comparison for the frozen desktop-reading notebook."""
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright


# Requested text, two actual button labels and independent target index.
CASES = (
    ("Print Label","Print Table","Print Label",1),
    ("Change Size","Change Size","Change Side",0),
    ("Pause Timer","Reset Timer","Pause Timer",1),
    ("Panel Width","Panel Width","Panel Height",0),
    ("Save Copy","Save Copy","Save Draft",0),
    ("Read Later","Ready Later","Read Later",1),
    ("Close Panel","Close Panel","Clone Panel",0),
    ("Show Grid","Show Guide","Show Grid",1),
    ("New Folder","New Folder","New File",0),
    ("Reset Zoom","Reset View","Reset Zoom",1),
    ("Set Margin","Set Margin","Set Marker",0),
    ("Clear Search","Clear Sort","Clear Search",1),
    ("Pause Timer","Pause Timer","Pause Timer",None),
    ("Panel Width","Panel Width","Panel Width",None),
    ("Change Size","Change Size","Change Size",None),
    ("Open Ruler","Open Ruler","Open Ruler",None),
    ("New Folder","New Holder","New Folders",None),
    ("Print Label","Print Table","Print Labels",None),
    ("Read Later","ReadLater","Ready Later",None),
    ("Clear Search","Clear Starch","Clear Searches",None),
    ("Set Margin","Set Martian","Set Margins",None),
    ("Save Copy","Save Crop","Saved Copy",None),
    ("Show Grid","Show Grids","Show Guide",None),
    ("Reset Zoom","ResetZoom","Reset Room",None),
)


def capture(output):
    output.mkdir()
    records = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        page = browser.new_page(viewport={"width":920, "height":610}, device_scale_factor=1)
        for i, (request, first, second, target) in enumerate(CASES):
            family = ("Georgia", "Arial", "Tahoma", "Times New Roman")[(i + i//4) % 4]
            size = (19, 22, 18, 23, 20)[i % 5]
            light, dark = ("#eee7db", "#293749")
            face, ink = (light, dark) if (i + i//4) % 2 else (dark, light)
            positions = [(42 + (i%5)*12, 110 + (i%4)*18), (515 - (i%4)*11, 324 - (i%5)*13)]
            if i%3==0:
                positions.reverse()
            w, h = 218 + (i%4)*8, 50 + (i%3)*4
            controls = "".join(f'<button style="left:{x}px;top:{y}px">{escape(word)}</button>'
                               for (x,y),word in zip(positions,(first,second)))
            page.set_content(f'<style>body{{background:#63817c}}button{{position:absolute;width:{w}px;height:{h}px;'
                             f'border:1px solid #a7a2a9;border-radius:4px;background:{face};color:{ink};'
                             f'font:400 {size}px "{family}"}}</style>'+controls)
            jpeg = page.screenshot(type="jpeg", quality=(87,91,83)[i%3])
            key = sha256(jpeg).hexdigest()
            (output/(key+".jpg")).write_bytes(jpeg)
            records.append(dict(camera=key, requested=request, labels=[first,second], expected=target, font=family,
                                size=[920,610], boxes=[[x,y,x+w,y+h] for x,y in positions]))
        browser.close()
    (output/"cases.json").write_text(json.dumps(records,indent=2)+"\n")


if __name__ == "__main__":
    capture(Path(sys.argv[1]))
