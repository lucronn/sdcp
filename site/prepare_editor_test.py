"""Build the viewer inputs from the two archived editor benchmark records."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from statistics import median
from zipfile import ZipFile

from PIL import Image


SITE = Path(__file__).resolve().parent
SOURCE = SITE.parent / 'benchmarks/desktop-demos/first-changed-text'


def prepare():
    output = SITE / 'editor-test'
    images = output / 'images'
    images.mkdir(exist_ok=True)
    controls = json.loads((SOURCE/'controls.json').read_text())
    methods = {(r['trial'],r['action']):r['methods'] for r in controls['results']}
    cases = []
    with ZipFile(SOURCE/'source-pairs.zip') as originals, ZipFile(SOURCE/'watch-patches.zip') as patches:
        for index,row in enumerate(json.loads((SOURCE/'holdout.json').read_text())['results'], 1):
            trial, action = row['trial'], row['group']
            stem = f'holdout/{trial}-{action}'
            for i, moment in enumerate(('before','after')):
                data = originals.read(f'{stem}-{moment}.png')
                image = Image.open(BytesIO(data)).convert('RGBA')
                assert sha256(image.tobytes()).hexdigest() == row['pixel_hashes'][i]
                (images/f'{index}-{moment}.png').write_bytes(data)
            scope = row['methods']['text']
            x,y,w,h = scope['bounds']
            band = image.crop((x,y,x+w,y+h))
            stored = Image.open(BytesIO(patches.read(scope['image']))).convert('RGBA')
            assert band.tobytes() == stored.tobytes() and sha256(stored.tobytes()).hexdigest() == scope['pixels']
            selected = band.crop((0,0,scope['stroke'][1],h)) if scope['stroke'] else band
            selected.save(images/f'{index}-read.png')
            case = dict(id=index, editor={'mousepad':'Mousepad','gnome-text-editor':'GNOME Text Editor'}[row['app']],
                        edit=action, expected=row['expected'][1], previous=row['expected'][0],
                        frame=row['frames'][1], bounds=[x,y,selected.width,selected.height],
                        changed=scope['changed'], stroke=scope['stroke'])
            case['image_sha256'] = {kind:sha256((images/f'{index}-{kind}.png').read_bytes()).hexdigest()
                                    for kind in ('before','after','read')}
            for label, key, view in (('full','full',image),('sdcp','moving_stroke',selected)):
                m = methods[trial,action][key]
                assert view.width*view.height == m['pixels']
                if label == 'sdcp':
                    assert m['text'] == scope['text']
                case[label] = dict(text=m['text'], found=m['found'], ms=round(median(m['ms']),2), pixels=m['pixels'])
            cases.append(case)
    assert len(cases) == len(methods) == 24 and sum(c['sdcp']['found'] for c in cases) == 18
    assert sum(c['full']['found'] for c in cases) == 4
    (output/'cases.json').write_text(json.dumps(cases,indent=2,ensure_ascii=False)+'\n')


if __name__ == '__main__':
    prepare()
