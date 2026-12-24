"""Compare RGB spans with independently coded JPEG block updates on one clip."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import struct
import zlib
import numpy as np
from PIL import Image
from changed_blocks import groups,refresh
from native import build


def export(game,destination,first=4946,count=41):
    codec=build()
    rows=json.loads((game/'pictures.json').read_bytes())
    frames={round(t*20):k for row in rows for t,k in row['recent']}
    keys={t['frame']:t['params'].get('key','wait').replace('Arrow','') for t in
          map(json.loads,(game/'turns.jsonl').read_bytes().splitlines())}
    root=destination/'updates'
    root.mkdir(parents=True,exist_ok=True)
    records=[]
    previous=prior_rgb=None
    sizes={}
    for tick in range(first,first+count):
        key=frames[tick]
        jpeg=(game/'pictures'/(key+'.jpg')).read_bytes()
        assert sha256(jpeg).hexdigest()==key
        sizes[key]=len(jpeg)
        blocks=codec(jpeg,'-restart','1B')
        assert codec(blocks,'-optimize')==jpeg
        current=groups(blocks)
        with Image.open(BytesIO(jpeg)) as im:
            rgb=np.asarray(im.convert('RGB'))
        height,width=rgb.shape[:2]
        if prior_rgb is None:
            encoded=zlib.compress(rgb.tobytes(),9)
            marked=height*width
        else:
            area=refresh(previous,current,(height,width))
            assert np.array_equal(rgb[~area],prior_rgb[~area])
            padded=np.pad(area,((0,0),(1,1)))
            y,x=np.where(padded[:,1:]!=padded[:,:-1])
            assert np.array_equal(y[::2],y[1::2])
            wire=bytearray(struct.pack('<I',len(x)//2))
            for row,left,right in zip(y[::2],x[::2],x[1::2],strict=True):
                wire.extend(struct.pack('<IH',int(row)*width+int(left),int(right-left)))
                wire.extend((rgb[row,left:right]^prior_rgb[row,left:right]).tobytes())
            encoded=zlib.compress(wire,9)
            marked=int(area.sum())
        rgb_bytes=len(encoded)
        header,_,units=current
        reset=previous is None or previous[:2]!=current[:2]
        changed=list(range(len(units))) if reset else [i for i,unit in enumerate(units) if unit!=previous[2][i]]
        wire=bytearray(struct.pack('<III',len(header) if reset else 0,len(units),len(changed)))
        if reset:
            wire.extend(header)
        for i in changed:
            wire.extend(struct.pack('<HI',i,len(units[i])))
            wire.extend(units[i])
        repeated=bool(records and key==records[-1]['jpeg'])
        encoded=b'' if repeated else zlib.compress(wire,9)
        packet_path=root/f'{tick}.bin'
        if repeated:
            assert not changed and marked==0
            packet_path.unlink(missing_ok=True)
        else:
            packet_path.write_bytes(encoded)
        records.append(dict(frame=tick,rgb=sha256(rgb.tobytes()).hexdigest(),jpeg=key,
                            canonical=sha256(blocks).hexdigest(),repeat_previous=repeated,
                            wire_sha256=None if repeated else sha256(encoded).hexdigest(),
                            original_bytes=len(jpeg),bytes=len(encoded),
                            rgb_span_bytes=rgb_bytes,marked=marked,
                            control=keys.get(max((f for f in keys if f<=tick),default=None),'opening')))
        previous,prior_rgb=current,rgb
    manifest=dict(width=width,height=height,hz=20,frames=records,
                  original_bytes=sum(r['original_bytes'] for r in records),distinct_jpegs=len(sizes),
                  distinct_jpeg_bytes=sum(sizes.values()),
                  update_bytes=sum(r['bytes'] for r in records),
                  rgb_span_bytes=sum(r['rgb_span_bytes'] for r in records))
    (destination/'camera.json').write_text(json.dumps(manifest,separators=(',',':'))+'\n')
    print(manifest['original_bytes'],manifest['update_bytes'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('game',type=Path)
    p.add_argument('destination',type=Path)
    p.add_argument('--first',type=int,default=4946)
    p.add_argument('--count',type=int,default=41)
    args=p.parse_args()
    export(args.game,args.destination,args.first,args.count)
