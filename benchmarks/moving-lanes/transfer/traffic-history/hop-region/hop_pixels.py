"""Compare every requested hop rectangle with a fresh full decode from the same original JPEG."""
from collections import OrderedDict
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'multiple-frogs'))
from replay import replay


def check(source,kit,root,game):
    return audit(source,kit,root/('onward-trial-'+game))


def audit(source,kit,game_directory,samples=None):
    sys.path[:0]=[str(source),str(kit)]
    import moving_lanes as reader
    full=reader.half_image
    region=reader.hop_band
    native=reader.read_rectangle
    counts={name:0 for name in ('already_decoded','native_rectangle','fallback','checks','crop_pixels','full_pixels')}
    originals=OrderedDict()
    proof=sha256()
    def decode(jpeg):
        img=full(jpeg)
        originals[id(img)]=(img,jpeg)
        if len(originals)>6:originals.popitem(last=False)
        return img
    def cropped(*args):
        img=native(*args)
        counts['native_rectangle' if img is not None else 'fallback']+=1
        return img
    def band(picture,size,box):
        cached=isinstance(picture,np.ndarray)
        native_before=counts['native_rectangle']
        if isinstance(picture,np.ndarray):
            checked,jpeg=originals[id(picture)]
            assert checked is picture
            counts['already_decoded']+=1
        else:
            jpeg=picture
        got=region(picture,size,box)
        img=full(jpeg)
        x,y,r,b=box
        reference=img[y:b,x:r]
        assert got.dtype==reference.dtype and got.shape==reference.shape and np.array_equal(got,reference)
        if samples is not None:
            method='reuse' if cached else 'native' if counts['native_rectangle']>native_before else 'full'
            samples.append(dict(image=sha256(jpeg).hexdigest(),box=list(box),method=method,
                                rgb_sha256=sha256(got.astype(np.uint8).tobytes()).hexdigest()))
        proof.update(sha256(jpeg).digest()+json.dumps(list(box)).encode()+got.tobytes())
        counts['checks']+=1
        counts['crop_pixels']+=got.shape[0]*got.shape[1]
        counts['full_pixels']+=img.shape[0]*img.shape[1]
        return got
    reader.half_image=decode
    reader.hop_band=band
    reader.read_rectangle=cropped
    controls=replay(source,kit,game_directory)
    assert controls['matching']==controls['turns'] and counts['checks']>0
    assert sum(counts[k] for k in ('already_decoded','native_rectangle','fallback'))==counts['checks']
    return dict(controls=controls,counts=counts,source_crop_sha256=proof.hexdigest())


if __name__=='__main__':
    source,kit,root=map(lambda s:Path(s).resolve(),sys.argv[1:4])
    print(json.dumps(check(source,kit,root,sys.argv[4]),indent=2))
