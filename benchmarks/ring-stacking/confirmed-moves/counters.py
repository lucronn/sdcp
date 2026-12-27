"""Place the original end-of-game counters beside their final boards."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageOps
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from film import BG, FAINT, INK, font


def draw(folders, image):
    rows = [("Original board", "Earlier player", folders[0]), ("Original board", "Revised player", folders[1]),
            ("Square board", "Earlier player", folders[2]), ("Square board", "Revised player", folders[3])]
    page = Image.new("RGB", (1000,730), BG)
    pen = ImageDraw.Draw(page)
    pen.text((26,14), "The game's own final counters", fill=INK, font=font(31,True))
    receipts = []
    for i,(case,label,folder) in enumerate(rows):
        x, y = 24+490*(i%2), 72+323*(i//2)
        recorded = json.loads((folder/"pictures.json").read_bytes())[-1]
        key = recorded["image"]
        path = folder/"pictures"/(key+".jpg")
        assert sha256(path.read_bytes()).hexdigest() == key
        with Image.open(path) as source:
            raw = source.convert("RGB")
        width, height = raw.size
        board = ImageOps.contain(raw, (456,228), Image.Resampling.LANCZOS)
        counter = raw.crop((width-66,0,width,20)).resize((132,40),Image.Resampling.NEAREST)
        pen.text((x,y),f"{case}   /   {label}",fill=INK,font=font(20,True))
        pen.rectangle((x,y+34,x+455,y+261),fill="black")
        page.paste(board, (x+(456-board.width)//2,y+34+(228-board.height)//2))
        pen.text((x,y+272),"Final counter",font=font(19),fill=FAINT)
        page.paste(counter, (x+134,y+266))
        receipts.append({"case":case,"player":label,"photo":key,"frame":recorded["frame"],"viewport":[width,height]})
    page.save(image)
    return receipts


if __name__ == "__main__":
    folders = [Path(arg) for arg in sys.argv[1:]]
    if len(folders) != 5:
        raise SystemExit("Provide the two original-board games, two square games and an image filename")
    print(json.dumps(draw(folders[:-1],folders[-1]),indent=2))
