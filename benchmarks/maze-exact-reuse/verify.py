"""Recompute the study decision and compare public original pictures with a fresh Pillow resize."""
from argparse import ArgumentParser
import ctypes
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from statistics import median
from struct import pack,unpack
import subprocess
import sys
from tempfile import TemporaryDirectory
from PIL import Image,ImageChops

sys.dont_write_bytecode=True
from evaluate import evaluate,load

HERE=Path(__file__).resolve().parent
def changed_spans(previous,current,box):
    def single(value):
        return unpack('f',pack('f',value))[0]
    def taps(lo,hi,count):
        scale=single(single(hi)-single(lo))/count
        return [int(single(lo)+(i+.5)*scale-scale+.5) for i in range(count)]
    xs=taps(box[0],box[2],720)
    ys=taps(box[1],box[3],480)
    delta=ImageChops.difference(previous,current)
    for x in range(0,720,24):
        changed=delta.crop((xs[x],0,xs[x+23]+4,1000)).getprojection()[1]
        for output_y, source_y in enumerate(ys):
            if any(changed[source_y:source_y+4]):
                yield x, output_y

def refresh_count(previous,current,box):
    return sum(1 for _ in changed_spans(previous,current,box))

def main(pictures):
    actual=evaluate(HERE)
    assert actual==load(HERE,'results.json')
    if actual['stage']=='live qualification finished':
        picture=actual['matched']['peak_pictures'][1]
        assert sha256((HERE/'score-156.jpg').read_bytes()).hexdigest()==picture['sha256']
        identities=load(HERE,'selection.json')
        expected=actual['candidate'] if actual['qualified'] else actual['selected_at_start']
        assert {r['host'] for r in identities}=={'mac','linux'} and len(identities)==2
        assert all(r['selected']==expected and r['target']=='by-sha256/'+expected+'.ipynb' for r in identities)
        control=load(HERE,'race-368-control.json')
        previous_relay=load(HERE.parent/'cave-three-nine/linux-maze-timing','gc-circuit-relay.json.gz')
        earlier={r['frame']:r for r in previous_relay if r['game']=='off_line'}
        assert control['steps']==len(earlier)==149
        controls={r['frame']:r for r in control['rows']}
        assert set(controls)=={364,368,372,376}
        for frame,row in controls.items():
            timer=earlier[frame]
            assert row['action'][0]==timer['move'] and row['relay_ms']==timer['relay_ms']
            assert row['agent_wall_ns']==timer['agent_wall_ns'] and row['agent_cpu_ns']==timer['agent_cpu_ns']
        race=load(HERE,'linux-circuit.json.gz')['games']['off_line']
        turns={r['frame']:r for r in race['turns']}
        current=turns[368]
        assert current['sha256']==controls[368]['sha256'] and current['action']==controls[368]['action']
        assert current['relay_ms']>180 and current['wall_ns']<3_000_000
        assert 372 in race['missing'] and turns[376]['previous']['ok']
        assert turns[376]['previous']['tool']==current['action'][0]
    frozen=load(HERE,'frozen.json')
    assert sha256((HERE/'candidate.patch').read_bytes()).hexdigest()==frozen['patch']
    optics=load(HERE,'mac-optics.json.gz')
    tile=1000/22; left,top=(1600-30*tile)/2,(1000-20*tile)/2
    crop=(left,top,left+30*tile,top+20*tile)
    repaint=load(HERE,'repaint.json')
    example=repaint['selected']
    assert median(r['refreshed_spans'] for r in repaint['pairs'])==repaint['median_refreshed_spans']==example['refreshed_spans']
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
    pairs=repaint['pairs'] if pictures is not None else [example]
    for pair in pairs:
        with Image.open(file_set[pair['before']]) as before, Image.open(file_set[pair['after']]) as after:
            assert refresh_count(before,after,crop)==pair['refreshed_spans']
    print(f'Checked {checked} complete RGB images against Pillow. Full study contains {optics["observations"]} observations.')
    print(json.dumps({k:actual[k] for k in ('cpu_pass','qualified','stage')}))
if __name__=='__main__':
    parser=ArgumentParser(description=__doc__);parser.add_argument('--pictures',type=Path);main(parser.parse_args().pictures)
