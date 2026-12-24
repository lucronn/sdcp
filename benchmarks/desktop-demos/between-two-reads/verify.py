"""Compile the shipped desktop matcher and replay each picture in the public exhibit."""
import base64
import ctypes as ct
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import subprocess
import tempfile

from PIL import Image

HERE = Path(__file__).resolve().parent
SITE = HERE.parents[2] / 'site/word-history'


def check():
    data = json.loads((SITE/'readings.json').read_bytes())
    source = HERE/'sdcp_reading_proof.c'
    assert sha256(source.read_bytes()).hexdigest() == data['matcher_sha256']
    cases = data['cases']
    assert len(cases) == 8 and len({v['word'] for v in cases}) == 8
    total = wrong = 0
    with tempfile.TemporaryDirectory() as temp:
        binary = Path(temp) / 'matcher.so'
        subprocess.run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-shared','-fPIC',
                        str(source),'-o',str(binary)],check=True)
        match = ct.CDLL(str(binary)).sdcp_reading_match
        match.argtypes = [ct.c_char_p,ct.c_uint,ct.c_uint,ct.c_char_p,ct.c_uint,ct.c_uint,
                          ct.POINTER(ct.c_int32),ct.POINTER(ct.c_uint8)]
        match.restype = ct.c_int
        for case in cases:
            x,y,w,h = case['field']
            sequence = case['sequence']
            assert sequence[0]['field_sha256'] == sequence[-1]['field_sha256'] and case['same_end_pixels']
            for key, shot in zip(case['endpoint_images'],(sequence[0],sequence[-1]),strict=True):
                file = SITE/'frames'/(key+'.png')
                assert sha256(file.read_bytes()).hexdigest() == key
                with Image.open(file) as im:
                    assert im.size == (w,h) and sha256(im.tobytes()).hexdigest() == shot['field_sha256']
            assert case['repeat_ocr_calls'] == case['observer_images'] == 0 and case['reply_bytes'] == 192
            assert case['query_frame'] >= sequence[-1]['frame']
            assert all(a['front']+1 == b['front'] and a['paint_ns'] < b['paint_ns']
                       for a,b in zip(sequence,sequence[1:]))
            first = next(s for s in sequence if s['state'] != 'present')
            again = next(s for s in sequence if s['frame'] > first['frame'] and s['state'] == 'present')
            assert [first['frame'],again['frame']] == [case['first_break'],case['first_return']]
            assert round((again['paint_ns']-first['paint_ns'])/1e6,3) == case['interruption_ms']
            for shot in sequence:
                file = SITE/'frames'/(shot['image']+'.png')
                assert sha256(file.read_bytes()).hexdigest() == shot['image']
                with Image.open(file) as im:
                    assert im.size == tuple(case['context_bounds'][2:]) and im.mode == 'RGBA'
                    raw = im.crop((x,y,x+w,y+h)).tobytes()
                assert sha256(raw).hexdigest() == shot['field_sha256']
                for other in cases:
                    labels = base64.b64decode(other['labels'],validate=True)
                    box,paper = (ct.c_int32*4)(),ct.c_uint8()
                    accepted = match(raw,w,h,labels,*other['pattern_size'],box,ct.byref(paper)) == 1
                    assert accepted == (case == other and shot['state'] == 'present'), (case['word'],shot['frame'],other['word'])
                    wrong += case != other
                total += 1
    return dict(selections=len(cases), distinct_runs=len({c['run'] for c in cases}),
                presented_fields=total, wrong_word_comparisons=wrong,
                keys_to_guest_median_ms=round(median(c['selection_key_to_guest_ms'] for c in cases),2),
                eager_crop_median_ms=round(median(c['eager_crop_ms'] for c in cases),2))


if __name__ == '__main__':
    print(json.dumps(check(),indent=2))
