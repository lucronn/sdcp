"""Unseen label combinations and layouts, fixed before either participant reads them."""
from html import escape
from pathlib import Path
from hashlib import sha256
import json
from playwright.sync_api import sync_playwright

# Requested words, pictured alternatives, expected button (None asks the reader to abstain).
CASES = [
    ("Calm Water Mode", ("Fast River Mode", "Calm Water Mode"), 1),
    ("Silver Mode", ("Silver Mode", "River Mode"), 0),
    ("Wild Plum Mode", ("Wild Plum Mode", "Clear Sky Mode"), 0),
    ("Clear Sky Mode", ("Tall Hill Mode", "Clear Sky Mode"), 1),
    ("Still Lake Mode", ("Dry Bank Mode", "Still Lake Mode"), 1),
    ("Blue Hill Mode", ("Blue Hill Mode", "Deep Pond Mode"), 0),
    ("Quiet Sand Mode", ("Quiet Sand Mode", "Soft Sand Mode"), 0),
    ("Flat Trail Mode", ("Wind Mode", "Flat Trail Mode"), 1),
    ("Silver Mode", ("Silver Mode", "Silver Mode"), None),
    ("Calm Water Mode", ("CalmWater Mode", "Calm Winter Mode"), None),
    ("Tall Pine Mode", ("Tal Pine Mode", "Tall Pink Mode"), None),
    ("Mild Wind Mode", ("Wild Wind Mode", "Mild Wing Mode"), None),
    ("Hill Mode", ("Hiil Mode", "Hilt Mode"), None),
    ("Open File Mode", ("Open FiIe Mode", "Open File Mode"), None),
]
def capture(output):
    output.mkdir()
    registry=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel="chrome")
        page=browser.new_page(viewport={"width":1000,"height":650},device_scale_factor=1)
        for i,(wanted,labels,expected) in enumerate(CASES):
            pos=[(59+11*(i%5),123+19*(i%3)),(525-7*(i%4),303-13*(i%5))]
            if i%3==1:
                pos.reverse()
            face,ink=(("#e4e7dd","#282a31"),("#353245","#f8eee0"))[i%2]
            size=(17,20,23,21,24)[i%5]
            controls="".join(f'<button style="left:{x}px;top:{y}px">{escape(word)}</button>' for (x,y),word in zip(pos,labels))
            page.set_content(f'<style>body{{background:#516d85}}button{{position:absolute;width:248px;height:53px;border:1px solid #a5a8af;border-radius:5px;background:{face};color:{ink};font:400 {size}px Arial,sans-serif}}</style>'+controls)
            jpeg=page.screenshot(type="jpeg",quality=(87,91,82,85)[i%4])
            key=sha256(jpeg).hexdigest()
            (output/(key+".jpg")).write_bytes(jpeg)
            registry.append(dict(camera=key,requested=wanted,labels=labels,expected=expected,
                                 boxes=[[x,y,x+248,y+53] for x,y in pos],size=[1000,650]))
        browser.close()
    (output/"cases.json").write_text(json.dumps(registry,indent=2)+"\n")
if __name__=="__main__":
    import sys
    capture(Path(sys.argv[1]))
