"""Recompute the study decision and compare public original pictures with a fresh Pillow resize."""
from argparse import ArgumentParser
import ctypes
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from PIL import Image

sys.dont_write_bytecode=True
from evaluate import evaluate,load

HERE=Path(__file__).resolve().parent
def main(pictures):
    actual=evaluate(HERE)
    assert actual==load(HERE,'results.json')
    frozen=load(HERE,'frozen.json')
    assert sha256((HERE/'candidate.patch').read_bytes()).hexdigest()==frozen['patch']
    optics=load(HERE,'mac-optics.json.gz')
    tile=1000/22; left,top=(1600-30*tile)/2,(1000-20*tile)/2
    crop=(left,top,left+30*tile,top+20*tile)
    example=load(HERE,'repaint.json')['selected']
    file_set={}
    if pictures is None:
        for p in (HERE.parent/'fresh-maze').glob('20*/pictures/*.jpg'):
            file_set[p.stem]=p
        for p in (HERE.parent/'maze-board-scale/opening').glob('*.jpg'):
            file_set[p.stem]=p
        for p in (HERE/'example').glob('*.jpg'):
            file_set[p.stem]=p
    else:
        for p in pictures.glob('*.jpg'):
            file_set[p.stem]=p
        assert set(r['sha256'] for r in optics['rows'])<=file_set.keys()
    kernel=(HERE/'maze_filter.c').read_text()
    patch=(HERE/'candidate.patch').read_text()
    assert '\n'.join('+'+line for line in kernel.splitlines())+'\n' in patch
    checked=0
    with TemporaryDirectory() as tmp:
        lib=Path(tmp)/'repaint.so'
        result=subprocess.run(['cc','-std=c11','-O2','-fPIC','-shared','-x','c','-','-o',str(lib)],
                              input='#include <stddef.h>\n#include <string.h>\n'+kernel,text=True,capture_output=True)
        if result.returncode:raise RuntimeError(result.stderr)
        function=ctypes.CDLL(str(lib)).sdcp_maze_board_v1
        function.argtypes=(ctypes.c_void_p,ctypes.c_size_t)*4
        function.restype=ctypes.c_int
        horizontal=ctypes.create_string_buffer(720*1000*3)
        board=ctypes.create_string_buffer(720*480*3)
        previous=None; group=None
        for row in optics['rows']:
            if row['group']!=group:
                group=row['group'];previous=None
            if row['sha256'] not in file_set:continue
            jpeg=file_set[row['sha256']].read_bytes()
            assert sha256(jpeg).hexdigest()==row['sha256']
            with Image.open(BytesIO(jpeg)) as im:
                assert im.mode=='RGB' and im.size==(1600,1000)
                source=im.tobytes()
                oracle=im.resize((720,480),Image.Resampling.BILINEAR,box=crop).tobytes()
            assert function(source,len(source),previous,len(previous) if previous is not None else 0,
                            horizontal,len(horizontal),board,len(board))
            assert board.raw==oracle and sha256(oracle).hexdigest()==row['board']
            previous=source;checked+=1
            if row['sha256']==example['after']:
                assert row['frame']==example['after_frame'] and row['group']==example['group']
    assert checked==(optics['observations'] if pictures is not None else sum(r['sha256'] in file_set for r in optics['rows']))
    assert checked>=64
    print(f'Checked {checked} complete RGB images against Pillow. Full study contains {optics["observations"]} observations.')
    print(json.dumps({k:actual[k] for k in ('cpu_pass','qualified','stage')}))
if __name__=='__main__':
    parser=ArgumentParser(description=__doc__);parser.add_argument('--pictures',type=Path);main(parser.parse_args().pictures)
