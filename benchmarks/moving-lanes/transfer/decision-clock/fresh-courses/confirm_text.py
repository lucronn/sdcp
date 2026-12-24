"""Transcribe endpoint banners and bind them to the original JPEGs."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from PIL import Image, ImageChops, ImageOps
import tesserocr


def read(game,key,engine):
    path=game/'pictures'/(key+'.jpg')
    data=path.read_bytes()
    assert sha256(data).hexdigest()==key
    with Image.open(path) as im:
        r,g,b=im.crop((344,11,523,45)).convert('RGB').split()
    pixels=ImageChops.darker(ImageChops.darker(r,g),b).point(lambda v:255 if v>225 else 0)
    if pixels.getbbox() is None:
        return dict(jpeg=key,text='',confidence=None,white_pixels=0)
    page=ImageOps.invert(pixels).resize((pixels.width*3,pixels.height*3),Image.Resampling.NEAREST)
    engine.SetImage(ImageOps.expand(page,border=16,fill=255))
    value=engine.GetUTF8Text().strip()
    confidence=engine.MeanTextConf()
    engine.Clear()
    engine.ClearAdaptiveClassifier()
    return dict(jpeg=key,text=value,confidence=confidence,white_pixels=pixels.histogram()[255])


def confirm(root,model,courses=('january','february','march')):
    result={}
    with tesserocr.PyTessBaseAPI(path=str(model),lang='eng',psm=tesserocr.PSM.SINGLE_LINE) as engine:
        for course in courses:
            pair={}
            for role in ('release','trial'):
                game=root/course/'cameras'/role
                scores=json.loads((root/course/(role+'.json')).read_bytes())
                ending=scores['ending']
                last=read(game,scores['last_jpeg'],engine)
                witness=next((item for item in scores['ending_changes'] if item['text']==ending),None)
                evidence=dict(last=last)
                if ending in ('You Win!','Game Over'):
                    assert last['text']==ending and witness is not None
                    for k in ('first_jpeg','next_jpeg'):
                        observed=read(game,witness[k],engine)
                        assert observed['text']==ending
                        evidence[k]=observed
                    evidence['first_seconds']=witness['seconds']
                pair[role]=evidence
            result[course]=pair
    return dict(engine=tesserocr.tesseract_version().splitlines()[0],
                model_sha256=sha256((model/'eng.traineddata').read_bytes()).hexdigest(),courses=result)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('games','model','output'):
        parser.add_argument(name,type=Path)
    parser.add_argument('--courses',nargs='+',default=['january','february','march'])
    args=parser.parse_args()
    args.output.write_text(json.dumps(confirm(args.games,args.model,args.courses),indent=2)+'\n')
