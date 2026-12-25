"""Render 32 independent two-button screens and store the evaluator's answers separately."""
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import sys

from playwright.sync_api import sync_playwright


PAIRS = (
    ("Amber Gate", "Ashen Grove"), ("Oak Trail", "Ocean Track"),
    ("Raven Path", "Reed Point"), ("Peach Hill", "Peak Harbor"),
    ("Lunar Vale", "Linen Valley"), ("Maple Road", "Moss Ridge"),
    ("Olive Branch", "Ochre Brook"), ("Dawn Coast", "Dune Cove"),
    ("Copper Trail", "Cedar Track"), ("Fern Valley", "Flint Vale"),
    ("Snow Field", "Slate Ford"), ("Misty Bay", "Meadow Bank"),
    ("Rusty Gate", "Rocky Glen"), ("Birch Lane", "Blue Lagoon"),
    ("Wren Point", "Willow Pond"), ("Violet Park", "Vine Peak"),
)
NEAR = (
    ("Amber Gate", "Amber Gait"), ("Oak Trail", "Oak Trial"),
    ("Raven Path", "Raven Pats"), ("Peach Hill", "Peach Hills"),
    ("Lunar Vale", "LunarVal e"), ("Maple Road", "Maple Rod"),
    ("Olive Branch", "OliveBranch"), ("Dawn Coast", "Dawn Cost"),
)


def capture(output):
    output.mkdir()
    cases = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        page = browser.new_page(viewport={"width": 1024, "height": 680}, device_scale_factor=1)
        for index in range(32):
            positive = index < 16
            wanted, rival = PAIRS[index % len(PAIRS)]
            if positive:
                labels, kind = [wanted, rival], "available"
            elif index < 24:
                labels, kind = [wanted, wanted], "duplicate"
            else:
                wanted, near = NEAR[index - 24]
                labels, kind = [near, PAIRS[index - 24][1]], "absent"
            swap = (index % 4 in (1, 2))
            if swap:
                labels.reverse()
            family = ("Arial", "Verdana", "Georgia", "Arial")[index % 4]
            size = (18, 23, 20, 21, 24)[index % 5]
            face, ink = (("#eee9e3", "#242a32"), ("#323844", "#f6f1e8"))[(index // 2) % 2]
            pos = [(55 + 9 * (index % 6), 165 + 12 * (index % 4)),
                   (625 - 13 * (index % 5), 330 - 8 * (index % 7))]
            width, height = 240 + (index % 3) * 7, 50 + (index % 3) * 3
            buttons = "".join(f'<button style="left:{x}px;top:{y}px">{escape(label)}</button>'
                              for (x, y), label in zip(pos, labels))
            page.set_content(f'<style>body{{background:#536e82}}button{{position:absolute;width:{width}px;'
                             f'height:{height}px;background:{face};color:{ink};border:1px solid #9ca6ab;'
                             f'border-radius:5px;font:400 {size}px {family}}}</style>' + buttons)
            jpg = page.screenshot(type="jpeg", quality=(91, 84, 88)[index % 3])
            key = sha256(jpg).hexdigest()
            (output / (key + ".jpg")).write_bytes(jpg)
            cases.append(dict(camera=key, requested=wanted, labels=labels, kind=kind,
                              expected=int(swap) if positive else None, font=family, font_px=size,
                              boxes=[[x, y, x + width, y + height] for x, y in pos], size=[1024, 680]))
        browser.close()
    (output / "cases.json").write_text(json.dumps(cases, indent=2) + "\n")


if __name__ == "__main__":
    capture(Path(sys.argv[1]))
