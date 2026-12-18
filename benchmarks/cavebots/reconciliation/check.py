"""Reconcile each pictured dig through the observation immediately before the next input."""
import argparse
from collections import Counter
import csv
from functools import lru_cache
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
from zipfile import ZipFile

from PIL import Image
from pixels import CAVE_BLOCK_PROBES, cave_ink, cave_number, cave_rock, cave_vote, warning

HERE = Path(__file__).resolve().parent


class Regions:
    number_reader = staticmethod(cave_number)

    def __init__(self, archive):
        self.archive = archive

    @lru_cache(maxsize=4096)
    def image(self, digest, size):
        data = self.archive.read(digest)
        assert sha256(data).hexdigest() == digest
        return Image.frombytes('RGB',size,data)

    @lru_cache(maxsize=4096)
    def tile(self, digest):
        image = self.image(digest,(13,13))
        colors = [image.getpixel((6+x,6+y)) for x,y in CAVE_BLOCK_PROBES]
        return cave_vote(*colors),tuple(cave_rock(c) for c in colors)

    @lru_cache(maxsize=4096)
    def stone(self, digest, corrected=True):
        return self.number_reader(cave_ink(self.image(digest,(80,28))),0,corrected=corrected)

    @lru_cache(maxsize=4096)
    def message(self, digest):
        return warning(self.image(digest,(138,16)))


def accepted(prev, row):
    a = row['previous']
    f, now, grid = prev['frame'],row['frame'],row['cadence']
    ran, received = a.get('run_frame'),a.get('received_frame')
    return (row['scene'] == prev['scene'] == 'battle' and now-f == grid == prev['cadence']
            and row['seconds'] > prev['seconds'] and a.get('frame') == now and a.get('tool') == prev['tool']
            and a.get('ok') is True and not any(a.get(k) for k in ('error','dropped','replaced','notice'))
            and type(ran) is int and type(received) is int and f < ran <= received <= now)


def tooltip(image, samples):
    ink = cave_ink(image).convert('1')
    patterns = [int.from_bytes(ink.crop((x,y,x+24,y+11)).tobytes(),'big') for x in range(5) for y in range(5)]
    ranked = sorted((min((p^ref).bit_count() for p in patterns),name) for name,ref in samples.items())
    if ranked[0][0]<=36 and (len(ranked)==1 or ranked[1][0]-ranked[0][0]>=8):
        return ranked[0][1]
    return None


def purchases(rows, regions, corrected=True):
    site={'site':0x8c00008c1030cc7c78fcfcf9fcfce1dcfcc185fcc000fc00000000000000}
    recipes={'power':0x780000fc0000c000e084fdff8dff8d8dfd8d8df98ffdf18dfcf085000000000000,
             'smelter':0xf80000e80000ccf878fdfffcfffffe4ffffe0ffffcfffff8fcfff8000000}
    costs={'power':(0,1,6),'smelter':(3,2,5)}
    result=[]
    for i,row in enumerate(rows):
        offer=row.get('offer_pixels')
        if not offer:
            continue
        assert row['tool']=='press_key' and row['params'].get('key')=='q'
        if not tooltip(regions.image(offer['site'],(28,15)),site):
            continue
        recipe=tooltip(regions.image(offer['recipe'],(28,15)),recipes)
        funds=[regions.stone(offer[k],corrected) for k in ('energy','iron','stone')]
        if recipe is None or any(v is None or v<need for v,need in zip(funds,costs[recipe])):
            continue
        cost=costs[recipe][2]
        for j in range(i+1,len(rows)):
            after=rows[j]
            if after['seconds']-row['seconds']>1.600001 or not accepted(rows[j-1],after):
                break
            value=regions.stone(after['build_stone'],corrected) if after.get('build_stone') else None
            if value==funds[2]-cost:
                result.append(dict(frame=row['frame'],observed=after['frame'],recipe=recipe,stone=funds[2],after=value,cost=cost))
                break
            if after['tool']!='skip':
                break
    return result


def window(start, after, regions, original, next_control):
    click = start['issued']
    x,y = click['point']
    point = f'{x},{y}'
    patch = start['regions'][point]
    kind,votes = regions.tile(patch[0])
    initial = regions.stone(patch[1])
    assert (kind,regions.stone(patch[1],False)) == (click['kind'],click['stone']) and votes.count(kind) >= 3
    assert start['tool'] == 'click' and (start['params']['x'],start['params']['y']) == (round(x*1600/960),round(y*900/540))
    clean = True
    prev = start
    positive, messages, tiles, balances = [],[],[],[]
    missing, missing_warning, unreadable = [],[],[]
    applied = broken = unchanged = None
    for row in after:
        frame = row['frame']
        clean = clean and accepted(prev,row)
        if not clean and broken is None:
            broken = frame
        if clean and prev is start:
            applied = row['previous']['run_frame']
        prev = row
        patch = row['regions'].get(point) or [None,None,None]
        if not (patch[0] and patch[1]):
            missing.append(frame)
        if not patch[2]:
            missing_warning.append(frame)
        if not (clean and patch[0] and patch[1]):
            continue
        observed, votes = regions.tile(patch[0])
        stone = regions.stone(patch[1])
        if stone is None:
            unreadable.append(frame)
        elif stone != initial:
            balances.append(frame)
        if observed != kind and votes.count(kind)<3:
            tiles.append(frame)
            if stone is not None and stone>initial and row['seconds']-start['seconds']<=5.6+1e-8:
                positive.append(frame)
        if observed==kind and patch[2] and regions.message(patch[2]):
            messages.append(frame)
        if observed==kind and stone is not None and abs(row['seconds']-start['seconds']-5.6)<1e-6:
            unchanged = frame
    grid = start['cadence']
    pairs = lambda frames: [(a,b) for a,b in zip(frames,frames[1:]) if b-a == grid]
    confirmed, warned = pairs(positive),pairs(messages)
    if confirmed and warned:
        outcome = 'conflicting evidence'
    elif confirmed:
        outcome = 'excavated'
    elif warned:
        outcome = 'rejected'
    elif unchanged is not None:
        outcome = 'unchanged'
    elif next_control is None and original=='pending':
        outcome = 'pending'
    else:
        outcome = 'ambiguous'
    def frames(values):
        return ' '.join(map(str,values))
    return dict(click_frame=start['frame'],x=x,y=y,kind=kind,stone=initial,
                applied_frame=applied,next_input=next_control['frame'] if next_control else None,
                next_tool=next_control['tool'] if next_control else None,original=original,outcome=outcome,
                tile_changed=frames(tiles),balance_changed=frames(balances),joint_change=frames(positive),
                warning=frames(messages),first_confirmed=confirmed[0][1] if confirmed else None,
                first_rejection=warned[0][1] if warned else None,unchanged_frame=unchanged,
                missing_region=frames(missing),missing_warning_region=frames(missing_warning),
                unreadable_balance=frames(unreadable),first_broken_receipt=broken)


def analyze(folder, region_type=Regions):
    with gzip.open(folder/'observations.jsonl.gz','rt') as f:
        rows = [json.loads(line) for line in f]
    assert [r['frame'] for r in rows] == sorted({r['frame'] for r in rows})
    ends = {r['finished']['click_frame']:r['finished']['outcome'] for r in rows if 'finished' in r}
    results=[]
    with ZipFile(folder/'regions.zip') as archive:
        regions=region_type(archive)
        for i,start in enumerate(rows):
            if 'issued' not in start:
                continue
            after=[]
            next_control=None
            for row in rows[i+1:]:
                after.append(row)
                if row['tool']!='skip':
                    next_control=row
                    break
            result=window(start,after,regions,ends.get(start['frame'],'pending'),next_control)
            results.append(result)
    return rows,results


def summary(results):
    unresolved = [r for r in results if r['original']=='unverified']
    return dict(clicks=len(results),original=dict(Counter(r['original'] for r in results)),
                outcomes=dict(Counter(r['outcome'] for r in results)),
                recovered=dict(Counter(r['outcome'] for r in unresolved)),
                single_change_at_next_input=sum(r['outcome']=='ambiguous' and str(r['next_input'])==r['joint_change'] for r in unresolved))


def csv_text(results):
    from io import StringIO
    stream=StringIO()
    writer=csv.DictWriter(stream,results[0].keys(),lineterminator='\n')
    writer.writeheader()
    writer.writerows(results)
    return stream.getvalue()


def check(folder, region_type=Regions):
    rows,results=analyze(folder,region_type)
    assert (folder/'clicks.csv').read_text() == csv_text(results)
    baseline=json.loads((folder/'summary.json').read_text())
    assert summary(results)==baseline['counts']
    assert len(rows)==baseline['observations']
    if 'purchases' in baseline:
        receipt=json.loads((folder/'practice.json').read_text())
        by_frame={r['frame']:r for r in rows}
        assert receipt['steps']==len(rows)==receipt['frame_hashes']['frames']
        assert receipt['seed']==baseline['seed'] and receipt['game_s']==baseline['seconds']
        assert receipt['source_sha256']==baseline['source'] and receipt['notebook_sha256']==baseline['notebook']
        assert baseline['errors']=={k:receipt[k] for k in baseline['errors']}
        assert receipt['raw_score'] is None and receipt['wall_capped_s'] is None
        for a,b in zip(rows,rows[1:]):
            ack=b['previous']
            assert ack.get('ok') and ack.get('tool')==a['tool']
            assert not any(ack.get(k) for k in ('error','notice','dropped','replaced'))
            assert a['frame']<ack['run_frame']<=ack['received_frame']<=b['frame']
        for name in set(re.findall(r'"([\w-]+\.jpg)"',json.dumps(receipt))):
            frame=int(name.rsplit('-',1)[1].split('.')[0])
            assert sha256((folder/name).read_bytes()).hexdigest()==by_frame[frame]['hash']
        with ZipFile(folder/'regions.zip') as archive:
            regions=region_type(archive)
            assert purchases(rows,regions)==baseline['purchases']
            assert purchases(rows,regions,False)==baseline['legacy_purchases']
    for r in results:
        if r['original']=='excavated':
            assert r['outcome']=='excavated'
        elif r['original']=='unchanged':
            assert r['outcome'] in ('unchanged','rejected')
    print(folder.name, summary(results))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folders',type=Path,nargs='*')
    args=parser.parse_args()
    for folder in args.folders or sorted(p.parent for p in HERE.glob('*/summary.json')):
        check(folder)
