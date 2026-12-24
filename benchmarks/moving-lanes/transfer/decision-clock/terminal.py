"""Read the Linux ending text when its system font differs from the Mac reference."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from PIL import Image, ImageChops, ImageOps
import tesserocr


def terminal(game, ocr, output, role):
    packets=json.loads((game/'pictures.json').read_bytes())
    frames={round(t*20):key for p in packets for t,key in p['recent']}
    def original(key):
        jpeg=(game/'pictures'/(key+'.jpg')).read_bytes()
        assert sha256(jpeg).hexdigest()==key
        return jpeg
    def letters(frame):
        with Image.open(BytesIO(original(frames[frame]))) as im:
            r,g,b=im.crop((344,11,523,45)).convert('RGB').split()
        return ImageChops.darker(ImageChops.darker(r,g),b).point(lambda v:255 if v>225 else 0)
    def read(mask):
        page=ImageOps.invert(mask).resize((mask.width*3,mask.height*3),Image.Resampling.NEAREST)
        ocr.SetImage(ImageOps.expand(page,border=16,fill=255))
        text=ocr.GetUTF8Text().strip()
        confidence=ocr.MeanTextConf()
        ocr.Clear(); ocr.ClearAdaptiveClassifier()
        return text,confidence
    last=max(frames)
    reference=letters(last)
    name,conf=read(reference)
    assert name in ('Game Over','You Win!') and read(letters(last-1))[0]==name
    previous=seen=None
    for n in sorted(frames):
        mask=letters(n)
        pixels=mask.histogram()[255]
        matches=False
        if pixels>250:
            common=ImageChops.darker(mask,reference).histogram()[255]
            overlap=common/(pixels+reference.histogram()[255]-common)
            matches=overlap>=.9
        if matches and previous is not None and previous==n-1:
            first_text,first_conf=read(letters(previous))
            if first_text==name and read(mask)[0]==name:
                seen=previous
                break
        previous=n if matches else None
    assert seen is not None
    (output/(role+'-ending.jpg')).write_bytes(original(frames[seen]))
    return dict(text=name,first_frame=seen,first_seconds=seen/20,first_confidence=first_conf,
                first_camera_sha256=frames[seen],next_camera_sha256=frames[seen+1],
                last_frame=last,last_seconds=last/20,last_camera_sha256=frames[last],last_confidence=conf)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('games',type=Path)
    cli.add_argument('output',type=Path)
    cli.add_argument('--tessdata',type=str,required=True)
    args=cli.parse_args()
    args.output.mkdir(exist_ok=True,parents=True)
    with tesserocr.PyTessBaseAPI(path=args.tessdata,lang='eng',psm=tesserocr.PSM.SINGLE_LINE) as ocr:
        check={role:terminal(args.games/role,ocr,args.output,role) for role in ('release','trial')}
    check['ocr']=tesserocr.tesseract_version().splitlines()[0]
    check['model_sha256']=sha256((Path(args.tessdata)/'eng.traineddata').read_bytes()).hexdigest()
    (args.output/'linux-endings.json').write_text(json.dumps(check,indent=2)+'\n')
    print(json.dumps(check))
