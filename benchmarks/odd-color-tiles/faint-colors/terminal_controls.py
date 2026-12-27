"""Cross-check the win detector against earlier levels and edited end screens."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from PIL import Image,ImageDraw
from terminal import HERE,REFERENCES,header,ink,match,number_match,photo,read,verify


def controls(root,host):
    reference=photo(HERE/"terminal-reference"/(host+".jpg"),REFERENCES[host])
    number,message=ink(reference)
    negative=set()
    high=0
    for case in ("selected-wide","selected-square"):
        folder=root/case
        pics=json.loads((folder/"pictures.json").read_bytes())
        for key in {record["image"] for record in pics}:
            image=photo(folder/"pictures"/(key+".jpg"),key)
            if key in negative or read(image) is None:
                continue
            negative.add(key)
            observed,body=ink(image)
            corr=number_match(number,observed)
            high=max(high,corr)
            assert corr<.90
            assert len(body)<2 or min(match(a,b) for a,b in zip(message,body))<.84
    folder=root/"selected-square"
    key=json.loads((folder/"pictures.json").read_bytes())[-1]["image"]
    board=photo(folder/"pictures"/(key+".jpg"),key)
    # Work on the screenshot at its own size. The terminal and board came from the same square game.
    other=root/"revised-square"
    win_key=json.loads((other/"pictures.json").read_bytes())[-1]["image"]
    win=photo(other/"pictures"/(win_key+".jpg"),win_key)
    y=header(win)[1].shape[0]
    assert board.size==win.size
    bounds=(0,0,win.width,y)
    wrong_number=win.copy()
    wrong_number.paste(board.crop(bounds),bounds)
    wrong_body=board.copy()
    wrong_body.paste(win.crop(bounds),bounds)
    text_erased=win.copy()
    ImageDraw.Draw(text_erased).rectangle((0,y+2,win.width,win.height),fill="white")
    checks={}
    with TemporaryDirectory() as tmp:
        path=Path(tmp)
        (path/"pictures").mkdir()
        for label,image,receipt in (("real win",win,True),("level 29 over win message",wrong_number,True),
                                    ("level 30 over pieces",wrong_body,True),("erased message",text_erased,True),
                                    ("missing input receipt",win,False)):
            out=BytesIO()
            image.save(out,"PNG")
            raw=out.getvalue()
            key=sha256(raw).hexdigest()
            (path/"pictures"/(key+".jpg")).write_bytes(raw)
            record={"last_image":key,"last_frame":596,"hearts_per_unique_picture":{"3":1},
                    "checks":[{"outcome":"changed final level without a board","post_image":key,"frame":344,"applied_frame":345,"post_frame":352}] if receipt else []}
            result=verify(path,record,host)
            assert (result["win"] is True)==(label=="real win")
            checks[label]=result["win"]
    return {"real_board_pictures_checked":len(negative),"highest_nonterminal_number_correlation":high,"scorecard_controls":checks}


if __name__=="__main__":
    print(json.dumps(controls(Path(sys.argv[1]),sys.argv[2]),indent=2))
