"""Exercise altered opening pictures separately from the genuine live games."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from types import SimpleNamespace

from PIL import Image,ImageDraw,ImageFont


def check(folder,installed):
    sys.path.insert(0,str(installed))
    from agent import UnfamiliarGame
    cams=json.loads((folder/"pictures.json").read_bytes())
    key=cams[0]["image"]
    raw=(folder/"pictures"/(key+".jpg")).read_bytes()
    assert sha256(raw).hexdigest()==key
    original=Image.open(BytesIO(raw)).convert("RGB")
    assert original.size==(840,680)
    # These bounds are from the inspected first Ubuntu wide camera. Take the whole
    # pictured button, including its soft outer edge, for the duplicate control.
    box=(215,349,625,408)
    repeat=(215,515,625,574)
    c=original.crop(box)
    empty=original.copy()
    # Restore the inside gradient from the quiet columns alongside the inscription.
    fill=original.crop((320,360,324,395)).resize((165,35),Image.Resampling.NEAREST)
    empty.paste(fill,(338,360))
    alternate=empty.copy()
    d=ImageDraw.Draw(alternate)
    d.text((420,378),"View results",font=ImageFont.load_default(size=17),anchor="mm",fill=(14,18,24))
    duplicate=original.copy()
    duplicate.paste(c,repeat[:2])
    moved=empty.copy()
    # Cover the old button completely with adjacent, empty background.
    background=original.crop((215,494,625,553))
    moved.paste(background,box[:2])
    moved.paste(c,repeat[:2])
    report={}
    for name,image,expected in (("reencoded",original,box),("blank label",empty,None),
                                ("alternate label",alternate,None),("two buttons",duplicate,None),("moved button",moved,repeat)):
        buf=BytesIO()
        image.save(buf,format="JPEG",quality=90)
        blob=buf.getvalue()
        obs=SimpleNamespace(info=cams[0]["info"],frame=4,elapsed_s=.2,image=blob,last_action={},
                            held={"keys":[],"buttons":[],"pointer":None})
        tool,params=UnfamiliarGame().decide(obs)
        passed=(tool=="skip" if expected is None else tool=="click" and expected[0]<params["x"]<expected[2]
                and expected[1]<params["y"]<expected[3])
        report[name]={"sha256":sha256(blob).hexdigest(),"tool":tool,"params":params,"pass":passed}
    return {"original_image":key,"altered_camera_controls":report}


if __name__=="__main__":
    print(json.dumps(check(*(Path(x) for x in sys.argv[1:])),indent=2))
