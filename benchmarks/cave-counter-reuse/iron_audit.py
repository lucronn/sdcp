"""Count repetitions of the exact field mask from the visually reviewed original picture."""
from hashlib import sha256
import gzip
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile
from zipfile import ZipFile
from PIL import Image

def verify(folder):
    prior=folder.parent/'cavebots/touching-digits'
    sys.path.insert(0,str(prior))
    from decoder import cave_number
    from pixels import cave_ink
    with Image.open(folder/'before.jpg') as image:
        crop=image.convert('RGB').crop((544,828,770,868))
    with Image.open(folder/'iron.png') as retained:
        assert retained.size==crop.size and crop.tobytes()==retained.convert('RGB').tobytes()
    original_rows={r['frame']:r for r in json.loads(gzip.decompress((folder/'mac/pixels.json.gz').read_bytes()))}
    confirmed=[]
    with tarfile.open(folder/'iron-pictures.tar.xz') as originals:
        for entry in originals:
            frame=int(Path(entry.name).stem)
            row=original_rows[frame]
            jpeg=originals.extractfile(entry).read()
            assert sha256(jpeg).hexdigest()==row['jpeg'] and row['base'][1]==row['trial'][1]==19
            with Image.open(BytesIO(jpeg)) as image:
                assert crop.tobytes()==image.convert('RGB').crop((544,828,770,868)).tobytes()
            confirmed.append(frame)
    assert len(set(confirmed))==len(confirmed)>1 and 1416 in confirmed
    moves=json.loads(gzip.decompress((folder/'mac/calls.json.gz').read_bytes()))['actions']
    diagnostic=json.loads((folder/'iron-counterfactual.json').read_text())
    assert diagnostic['actual_balance_reads']==[m['frame'] for m in moves if m['read'] and m['frame'] in confirmed]
    controls=[[m['frame'],*m['base']] for m in moves]
    assert sha256(json.dumps(controls,sort_keys=True,separators=(',',':')).encode()).hexdigest()==diagnostic['control_sha256']
    assert diagnostic['changed']==[] and diagnostic['confirmed_prints']==len(confirmed) and diagnostic['moves_compared']==len(moves)
    with Image.open(folder/'before.jpg') as image:
        image.draft('RGB',(480,270))
        normal=image.convert('RGB').resize((960,540),Image.Resampling.BILINEAR)
    field=cave_ink(normal.crop((416,498,496,526)))
    mask=field.tobytes()
    assert cave_number(field,0,corrected=False)==19
    past={}
    for name in ('base','split','confirm','digit'):
        record=prior/name
        with ZipFile(record/'field-masks.zip') as z:
            ids={int(k) for k in z.namelist() if z.read(k)==mask}
        frames=json.loads(gzip.decompress((record/'field-frames.json.gz').read_bytes()))
        # Energy, iron, stone follow the frame number.
        past[name]=sum(iron in ids for _,energy,iron,stone in frames)
    episodes={}
    for host in ('mac','linux'):
        source=folder/host
        with ZipFile(source/'bands.zip') as z:
            hits=set()
            for key in z.namelist():
                band=Image.frombytes('RGB',(800,27),z.read(key))
                dense=Image.new('RGB',(800,450))
                dense.paste(band,(0,414))
                small=dense.resize((960,540),Image.Resampling.BILINEAR)
                if cave_ink(small.crop((416,498,496,526))).tobytes()==mask:
                    hits.add(key)
        saved=json.loads(gzip.decompress((source/'pixels.json.gz').read_bytes()))
        episodes[host]=sum(r['source'] in hits for r in saved)
    return dict(reference_frame=1416,reviewed_iron=13,decoder_iron=19,original_pictures_with_same_print=len(confirmed),
                corrected_reads_in_offline_replay=len(diagnostic['actual_balance_reads']),changed_moves_in_offline_replay=0,
                mask_sha256=sha256(mask).hexdigest(),matching_iron_masks_earlier_ten_minutes=past,
                matching_iron_masks_short_replays=episodes)
