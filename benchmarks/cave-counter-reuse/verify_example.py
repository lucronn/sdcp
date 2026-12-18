"""Check the paired original JPEGs against their measurements and pictured balances."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from PIL import Image

def verify_example(folder, calls, pixel_rows):
    samples=json.loads((folder/'example.json').read_text())
    assert len(samples)==2
    left,right=samples
    assert left['source']==right['source'] and left['sha256']!=right['sha256']
    assert left['frame']<right['frame'] and right['cache_hit'] and left['action']!=right['action']
    observations={p['frame']:p for p in pixel_rows}
    actions={p['frame']:p for p in calls}
    read_frames=[p['frame'] for p in calls if p['read']]
    assert read_frames[read_frames.index(left['frame'])+1]==right['frame']
    for row in samples:
        frame=row['frame']
        jpeg=(folder/row['file']).read_bytes()
        assert sha256(jpeg).hexdigest()==row['sha256']==observations[frame]['jpeg']
        assert row['balances']==observations[frame]['base'] and row['action']==actions[frame]['trial']
        assert row['cache_hit']==actions[frame]['hit']
        with Image.open(BytesIO(jpeg)) as picture:
            picture.draft('RGB',(480,270))
            assert picture.size==(800,450)
            band=picture.convert('RGB').crop((0,414,800,441))
            assert sha256(band.tobytes()).hexdigest()==row['source']==observations[frame]['source']
    return dict(frames=[s['frame'] for s in samples],balances=right['balances'],moves=[s['action'] for s in samples])
