"""Replay the published native pixel pairs. Use --ocr with the recorded English model."""
import argparse
import hashlib
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

from PIL import Image, ImageChops, ImageOps, ImageStat
import reader

HERE = Path(__file__).resolve().parent


def sha(data):
    return hashlib.sha256(data).hexdigest()


def recognize(api, patch):
    canvas = Image.new('RGB',patch.size,'white')
    canvas.paste(patch,mask=patch.getchannel('A'))
    if canvas.getcolors(maxcolors=1) is not None:
        return ''
    gray = canvas.convert('L')
    if ImageStat.Stat(gray).median[0] < 128:
        gray = ImageOps.invert(gray)
    image = ImageOps.expand(gray.resize((3*gray.width,3*gray.height),Image.Resampling.LANCZOS),border=12,fill='white')
    api.SetImage(image)
    lines = {}
    for line in api.GetTSVText(0).splitlines():
        values = line.split('\t',11)
        if len(values)==12 and values[0]=='5' and values[11].strip():
            lines.setdefault(tuple(values[1:5]),[]).append(values[11].strip())
    api.Clear()
    api.ClearAdaptiveClassifier()
    return '\n'.join(' '.join(words) for words in lines.values())


def verify(api=None):
    controls = json.loads((HERE/'controls.json').read_bytes())
    ordinary = {(r['trial'],r['action']):r['methods'] for r in controls['results']}
    with ZipFile(HERE/'source-pairs.zip') as original, ZipFile(HERE/'watch-patches.zip') as outputs:
        for group, file in (('development','development.json'),('holdout','holdout.json')):
            record = json.loads((HERE/file).read_bytes())
            counts = {'pixels':0,'text':0}
            for row in record['results']:
                stem = group+'/'+row['trial']+'-'+row['group']
                before, after = [Image.open(BytesIO(original.read(stem+'-'+side+'.png'))).convert('RGBA') for side in ('before','after')]
                raw, now = before.tobytes(), after.tobytes()
                assert [sha(raw),sha(now)] == row['pixel_hashes']
                x,y,w,h = row['area']
                assert x==y==0 and before.size==after.size==(w,h)
                tight = reader.changed_bounds(raw, now, w)
                band = reader.text_band(now,w,h,tight)
                stroke = reader.moving_end_stroke(raw,now,w,band,tight)
                l,t,right,bottom = ImageChops.difference(before.convert('RGB'),after.convert('RGB')).getbbox()
                assert tight == (l,t,right-l,bottom-t)
                for key,box in (('pixels',tight),('text',band)):
                    item = row['methods'][key]
                    assert list(tight)==item['changed'] and item['reads']==2 and list(box)==item['bounds']
                    if key=='text':
                        assert (list(stroke) if stroke else None)==item['stroke']
                    img=Image.open(BytesIO(outputs.read(item['image']))).convert('RGBA')
                    assert sha(img.tobytes())==item['pixels'] and img.tobytes()==reader.slice_rgba(now,w,box)
                    if key=='text' and stroke:
                        img=img.crop((0,0,stroke[1],img.height))
                    if api:
                        assert recognize(api,img)==item['text'],(stem,key)
                    exact = item['text'].strip().casefold()==row['expected'][1].casefold()
                    assert exact==item['exact']
                    counts[key] += exact
                if group=='holdout':
                    cases = ordinary[row['trial'],row['group']]
                    assert cases['moving_stroke']['text']==row['methods']['text']['text']
                    if api:
                        l,t,bw,bh=band
                        assert recognize(api,after)==cases['full']['text']
                        assert recognize(api,after.crop((l,t,l+bw,t+bh)))==cases['band']['text']
            assert counts==record['exact'] and len(record['results'])==record['cases']
            print(group,counts,'of',record['cases'])
    from statistics import median
    for key, value in controls['summary'].items():
        records=[r['methods'][key] for r in controls['results']]
        found=sum(r['expected'].casefold() in r['methods'][key]['text'].casefold().split() for r in controls['results'])
        assert value==dict(found=found,median_ms=round(median(median(m['ms']) for m in records),3),
                           median_pixels=median(m['pixels'] for m in records))
        print(key,found,'of',len(records),value['median_ms'],'ms')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--ocr',type=Path,metavar='TESSDATA_DIR')
    args=parser.parse_args()
    if args.ocr:
        import tesserocr
        assert sha((args.ocr/'eng.traineddata').read_bytes())=='7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2'
        with tesserocr.PyTessBaseAPI(path=str(args.ocr.resolve()),lang='eng',psm=tesserocr.PSM.SINGLE_BLOCK) as api:
            verify(api)
    else:
        verify()
