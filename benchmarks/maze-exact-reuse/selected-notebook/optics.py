"""Prove complete RGB, categorical, and ownership parity on pictured and controlled inputs."""
import ctypes
from hashlib import sha256
from io import BytesIO
import importlib.util
import json
from pathlib import Path
import random
import sys
from unittest.mock import patch
from PIL import Image

reference, trial, pictures, output = map(Path,sys.argv[1:])
sys.path.insert(0,str(trial))
import agent
import jpeg_rows

def load_module(name, file):
    spec=importlib.util.spec_from_file_location(name,file)
    mod=importlib.util.module_from_spec(spec)
    sys.modules[name]=mod
    spec.loader.exec_module(mod)
    return mod
baseline=load_module('reference_agent',reference/'agent.py')
size=(720,480)
box=jpeg_rows.MazeBoardFilter.box
rng=random.Random(4947)
checks=[]
def packed_image(im):
    data=im.tobytes()
    storage=ctypes.create_string_buffer(data,len(data))
    return jpeg_rows.RGBFrame(im.size,storage,None)

reader=agent.DungeonReadings()
raw=bytearray(rng.randbytes(1600*1000*3))
previous_image=None
previous_bytes=None
def check_raw(label, image, crop, native):
    global previous_image,previous_bytes
    wanted=image.resize(size,Image.Resampling.BILINEAR,box=crop).tobytes()
    actual=reader.normalize(image,size,crop,packed=packed_image(image))
    assert actual.tobytes()==wanted, label
    assert (reader.maze_filter is not None)==native, label
    if previous_image is not None: assert previous_image.tobytes()==previous_bytes, 'borrowed mutable board'
    previous_image,previous_bytes=actual,wanted
    checks.append(label)

for label, changes in [('noise',()),('outermost contributors',((116,44),(1484,956),(115,43),(1485,957))),
                       ('tile edge',((161,86),(162,87),(163,88),(164,89))),
                       ('opposite corners',((120,48),(1475,952))),
                       ('only HUD',((53,1),(900,2))),('identical',())]:
    for x,y in changes:
        start=(y*1600+x)*3
        raw[start:start+3]=bytes(255-v for v in raw[start:start+3])
    check_raw(label,Image.frombytes('RGB',(1600,1000),bytes(raw)),box,True)
im=Image.frombytes('RGB',(1600,1000),bytes(raw))
check_raw('different fractional crop',im,(box[0]+.75,box[1],box[2]+.75,box[3]),False)
check_raw('reenter from different crop',im,box,True)
other=Image.new('RGB',(801,1000),(251,125,8))
check_raw('different geometry',other,(1,1,800,999),False)
check_raw('reenter from different geometry',im,box,True)
reader=agent.DungeonReadings()
with patch.object(jpeg_rows,'_decoder',return_value=None):
    check_raw('missing native helper',im,box,False)
check_raw('native helper restored',im,box,True)

# A held and then returned Image must own its pixels across later resizes.
# Capture the exact bytes handed to each classifier, before any cell decisions.
def observing(module):
    class Observer(module.DungeonReadings):
        def read_tiles(self,board):
            self.board_bytes=board.tobytes()
            return super().read_tiles(board)
    return Observer()
old,new=observing(baseline),observing(agent)
formats=[]
for fmt,mode,sz,extra in [('JPEG','RGB',(1600,1000),{'progressive':True}),
                          ('PNG','RGB',(1600,1000),{}),('JPEG','L',(1600,1000),{}),
                          ('JPEG','RGB',(600,1200),{}),('JPEG','RGB',(1600,1000),{})]:
    f=BytesIO(); im.resize(sz).convert(mode).save(f,fmt,**extra); data=f.getvalue()
    assert baseline.dungeon_scene(data,old)==agent.dungeon_scene(data,new)
    assert old.board_bytes==new.board_bytes and old.levels==new.levels
    eligible = fmt=='JPEG' and mode=='RGB' and sz==(1600,1000) and not extra
    assert (new.maze_filter is not None)==eligible
    formats.append([fmt,mode,sz,extra])

rows=[]
old,new=observing(baseline),observing(agent)
for entry in json.loads((pictures/'manifest.json').read_text()):
    p=pictures/(entry['sha256']+'.jpg'); data=p.read_bytes()
    assert sha256(data).hexdigest()==entry['sha256']
    before=baseline.dungeon_scene(data,old); after=agent.dungeon_scene(data,new)
    assert before==after and old.board_bytes==new.board_bytes and old.levels==new.levels, entry
    assert new.maze_filter is not None and len(after[0])==600
    with Image.open(BytesIO(data)) as image:
        direct=image.resize(size,Image.Resampling.BILINEAR,box=box)
        assert direct.tobytes()==new.board_bytes
    rows.append(dict(**entry,board=sha256(new.board_bytes).hexdigest(),
                     levels=sha256(b''.join(new.levels)).hexdigest(),hud=after[1]))
result=dict(synthetic=checks,formats=formats,observations=len(rows),
            unique_pictures=len({r['sha256'] for r in rows}),rows=rows)
output.write_text(json.dumps(result,separators=(',',':'))+'\n')
print(len(checks),'cache transitions,',len(formats),'formats,',len(rows),'complete pictures and',len(rows)*600,'maze cells matched')
