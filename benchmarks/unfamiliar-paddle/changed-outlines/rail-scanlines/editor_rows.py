"""Check the installed SDCP scanline reader on recorded Linux editor fields."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
from itertools import groupby
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent


def check(project):
    sys.path.insert(0, str(project.resolve()))
    from desktop.change_scan import scanline_edges

    evidence = HERE.parents[3] / 'site/word-history'
    records = []
    for case in json.loads((evidence/'readings.json').read_bytes())['cases']:
        x, y, w, h = case['field']
        total = count = 0
        for frame in case['sequence']:
            png = (evidence/'frames'/(frame['image']+'.png')).read_bytes()
            assert sha256(png).hexdigest() == frame['image']
            with Image.open(BytesIO(png)) as image:
                field = image.crop((x,y,x+w,y+h)).convert('RGBA')
            assert sha256(field.tobytes()).hexdigest() == frame['field_sha256']
            rows = field.convert('L').resize((w,5), Image.Resampling.NEAREST)
            pixels = np.asarray(rows, dtype=np.int16)
            differences = pixels[:,2:] - pixels[:,:-2]
            signs = np.all(differences >= 45,axis=0).astype(int) - np.all(differences <= -45,axis=0)
            expected = []
            for sign, items in groupby(enumerate(signs,1), key=lambda pair: pair[1]):
                if sign:
                    xs = [column for column,_ in items]
                    expected.append(((xs[0]+xs[-1])/2,int(sign)))
            actual = scanline_edges(rows.tobytes(),w,5,45)
            assert actual == expected
            count += 1
            total += len(actual)
        records.append(dict(app=case['app'],frames=count,edge_runs=total))
    return records


if __name__ == '__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('project',type=Path)
    print(json.dumps(check(parser.parse_args().project), indent=2))
