"""Recalculate four matched Cavebots trials and verify each remembered purchase from original pictures."""
import argparse
import csv
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from PIL import Image

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / 'reconciliation'
sys.path.insert(0, str(PREVIOUS))
from check import Regions, accepted, check as check_run, tooltip
from pixels import cave_ink, cave_number

PARENTS = {'before':'before', 'refill':'before', 'confirm':'candidate', 'digit':'corrected'}
COSTS = {'power':(0, 1, 6), 'smelter':(3, 2, 5)}
SITE = {'site':0x8c00008c1030cc7c78fcfcf9fcfce1dcfcc185fcc000fc00000000000000}
RECIPES = {'power':0x780000fc0000c000e084fdff8dff8d8dfd8df98ffdf18dfcf085000000000000,
           'smelter':0xf80000e80000ccf878fdfffcfffffe4ffffe0ffffcfffff8fcfff8000000}


def read(path):
    return json.loads(path.read_text())


def observations(folder):
    with gzip.open(folder/'observations.jsonl.gz','rt') as stream:
        return [json.loads(line) for line in stream]


def difference(rows, previous):
    assert rows[0]['hash']==previous[0]['hash']
    by_frame={r['frame']:r for r in previous}
    first_input = first_picture = None
    for row in rows:
        old=by_frame.get(row['frame'])
        if old is None:
            continue
        if first_picture is None and row['hash']!=old['hash']:
            first_picture=row['frame']
        if first_input is None and (row['tool'],row['params'])!=(old['tool'],old['params']):
            first_input=dict(frame=row['frame'],same_picture=row['hash']==old['hash'],
                             previous=[old['tool'],old['params']],trial=[row['tool'],row['params']])
    return dict(first_input=first_input,first_different_picture=first_picture)


def original(row):
    picture=HERE/'pictures'/(row['hash']+'.jpg')
    assert sha256(picture.read_bytes()).hexdigest()==row['hash']
    with Image.open(picture) as source:
        assert source.size==(1600,900)
        source.draft('RGB',(480,270))
        return source.convert('RGB').resize((960,540),Image.Resampling.BILINEAR)


def balances(image):
    hud=cave_ink(image.crop((0,498,960,526)))
    return [cave_number(hud,left) for left in (123,416,749)]


def menu(image, hover):
    x,y=hover
    if tooltip(image.crop((x+6,y+32,x+34,y+47)),SITE)!='site':
        return None
    return tooltip(image.crop((x+62,y+54,x+90,y+69)),RECIPES)


def first_purchase():
    rows=read(HERE/'first-purchase.json')
    previous={r['frame']:r for r in observations(PREVIOUS/'candidate')}
    for row in rows:
        picture=original(row)
        assert balances(picture)==row['balances'] and menu(picture,(182,50))==row['menu']
    assert [r['frame'] for r in rows]==[5008,5012,5016,5020]
    assert all(accepted(a,b) for a,b in zip(rows,rows[1:]))
    prior,issue,applied,spent=rows
    assert prior['hash']==previous[5008]['hash'] and issue['hash']==previous[5012]['hash']
    assert previous[5012]['tool']=='click' and prior['tool']=='skip'
    assert prior['menu']==issue['menu']=='smelter'
    assert prior['balances']==[1,64,30] and issue['balances']==[5,64,30]
    assert [issue['tool'],issue['params']]==['press_key',{'key':'q'}]
    assert applied['tool']=='skip' and spent['balances']==[x-cost for x,cost in zip(issue['balances'],COSTS['smelter'])]
    print('Matched smelter purchase at 250.6 seconds, exact five-stone spend at 251.0 seconds.')


def verify_events(name, rows, summary, first):
    witness=read(HERE/name/'remembered.json')
    assert witness['matched_decisions']==len(rows)
    assert witness['first_difference']==(first['frame'] if first else None)
    index={r['frame']:i for i,r in enumerate(rows)}
    purchases={b['frame']:b for b in summary['purchases']}
    results=[]
    for event in witness['events']:
        i,j=index[event['inspected']],index[event['purchased']]
        start,end=rows[i],rows[j]
        assert 0 < end['seconds']-start['seconds'] < 6
        assert [end['tool'],end['params']]==['press_key',{'key':'q'}]
        pointer=next(k for k in range(i-1,-1,-1) if rows[k]['tool'] in ('move','click'))
        assert [round(rows[pointer]['params'][k]*.6) for k in ('x','y')]==event['hover']
        assert all(accepted(rows[k-1],rows[k]) for k in range(pointer+1,j+1))
        assert all(rows[k]['tool']=='skip' for k in range(i,j))
        assert event['hover']==end['offer_pixels']['point']
        low,high=original(start),original(end)
        recipe=event['recipe']
        assert menu(low,event['hover'])==menu(high,event['hover'])==recipe
        before,after=balances(low),balances(high)
        price=COSTS[recipe]
        measurable=None not in before+after
        affordable=measurable and any(v<c for v,c in zip(before,price)) and all(v>=c for v,c in zip(after,price))
        paid=purchases.get(end['frame'])
        assert event['spend']==(paid['observed'] if paid else None)
        stone_after=None
        if paid:
            after_row=rows[index[paid['observed']]]
            stone_after=balances(original(after_row))[2]
            assert paid['recipe']==recipe and stone_after==after[2]-price[2]
        if event['old_decision'] is not None:
            assert first and end['frame']==first['frame'] and first['same_picture']
            assert event['old_decision']==first['previous']
        results.append(dict(inspected=start['frame'],purchased=end['frame'],spend=event['spend'],
                            recipe=recipe,before=before,after=after,stone_after=stone_after,
                            verified=bool(affordable and paid)))
    return results


def result():
    first_purchase()
    data, events, differences = {}, {}, {}
    frozen=read(HERE/'notebooks.json')
    opening=None
    for name,parent in PARENTS.items():
        folder=HERE/name
        check_run(folder)
        report=read(folder/'summary.json')
        rows=observations(folder)
        battle=next(r for r in rows if r['scene']=='battle')
        if opening is None:
            opening=(battle['frame'],battle['hash'])
        assert (battle['frame'],battle['hash'])==opening
        assert report['seed']==frozen['before']['seed'] and report['seconds']==600
        assert report['source']==frozen[name]['source']
        assert report['notebook']==(frozen['before']['baseline'] if name=='before' else frozen[name]['notebook'])
        delta=difference(rows,observations(PREVIOUS/parent))
        if name=='confirm':
            assert delta['first_input']['frame']==5012 and delta['first_input']['same_picture']
            assert delta['first_different_picture']>5012
            for piece in read(HERE/'first-purchase.json'):
                actual=next(r for r in rows if r['frame']==piece['frame'])
                for key in ('hash','tool','params','previous'):
                    assert piece[key]==actual[key]
        differences[name]=delta
        proofs=[] if name=='before' else verify_events(name,rows,report,delta['first_input'])
        events[name]=proofs
        outcomes=report['counts']['outcomes']
        complete=([r['frame'] for r in rows]==list(range(4,12000,4)) and not any(report['errors'].values()))
        practice=read(folder/'practice.json')['practice_score']
        data[name]=dict(digs=outcomes.get('excavated',0),buildings=len(report['purchases']),
                        ambiguous=outcomes.get('ambiguous',0),purchases_after_refill=sum(e['verified'] for e in proofs),
                        observations=len(rows),controls=sum(r['tool']!='skip' for r in rows),
                        practice_score=practice,errors=report['errors'],complete=complete)
    baseline=data['before']
    assert baseline['complete']
    eligible=[name for name,r in data.items() if name!='before' and r['complete'] and r['purchases_after_refill']
              and r['digs']>baseline['digs'] and r['buildings']>=baseline['buildings']]
    selected=max(eligible,key=lambda n:(data[n]['digs'],data[n]['buildings']),default='before')
    return dict(selected=selected,eligible=eligible,runs=data,compared_to_parent=differences,refills=events)


def integration(selected):
    summary=read(HERE/'four-game'/'summary.json')
    assert summary['notebook']==read(HERE/selected/'summary.json')['notebook']
    assert {e['game'] for e in summary['episodes']}=={'asteroid_capitalist','off_line','cavebots','blarglike'}
    assert len(summary['episodes'])==4
    for e in summary['episodes']:
        folder=HERE/'four-game'/e['game']
        with (folder/'frames.csv').open() as stream:
            trace=list(csv.DictReader(stream))
        assert [int(r['frame']) for r in trace]==list(range(4,480,4))
        assert e['seconds']==24 and e['steps']==len(trace) and not any(e['errors'].values())
        assert sha256((folder/'last-hud.jpg').read_bytes()).hexdigest()==trace[-1]['sha256']


def tail_evidence(name):
    folder=HERE/name
    rows=observations(folder)
    tail=read(folder/'tail.json')
    last=next(r for r in reversed(rows) if r['tool']!='skip')
    assert last['frame']==tail['last_input'] and rows[-1]['frame']==tail['last_frame']
    assert [r['frame'] for r in rows if r['frame']>last['frame']]==[f for f,_ in tail['strips']]
    path=folder/'terminal.jpg'
    assert sha256(path.read_bytes()).hexdigest()==tail['terminal_hash']==rows[-1]['hash']
    with Image.open(path) as original_jpeg:
        original_jpeg.draft('RGB',(480,270))
        screen=original_jpeg.convert('RGB').resize((960,540),Image.Resampling.BILINEAR)
    terminal=screen.crop((749,498,829,526))
    ink=cave_ink(terminal)
    assert cave_number(ink,0)==tail['terminal_read']
    unreadable=matching=0
    with ZipFile(folder/'tail.zip') as archive:
        decoded={}
        for _,digest in tail['strips']:
            if digest not in decoded:
                data=archive.read(digest)
                assert sha256(data).hexdigest()==digest
                patch=cave_ink(Image.frombytes('RGB',(80,28),data))
                decoded[digest]=(cave_number(patch,0),patch.tobytes()==ink.tobytes())
            value,same=decoded[digest]
            unreadable+=value is None
            matching+=same
        if tail['strips']:
            assert sha256(terminal.tobytes()).hexdigest()==tail['strips'][-1][1]
    return dict(last_input_seconds=last['seconds'],seconds=round(rows[-1]['seconds']-last['seconds'],1),
                observations=len(tail['strips']),unreadable=unreadable,matching_final_ink=matching,
                final_ocr=tail['terminal_ocr'],final_read=tail['terminal_read'])


def prior_terminal():
    for expected in read(HERE/'prior-terminal.json'):
        folder=PREVIOUS/expected['run']
        rows=observations(folder)
        i=max(i for i,r in enumerate(rows) if r['tool']!='skip')
        start=rows[i]
        terminal=folder/'cave-battle-11996.jpg'
        assert sha256(terminal.read_bytes()).hexdigest()==expected['last_picture']==rows[-1]['hash']
        assert start['frame']==expected['last_input'] and start['issued']==expected['pending']
        with Image.open(terminal) as source:
            source.draft('RGB',(480,270))
            image=source.convert('RGB').resize((960,540),Image.Resampling.BILINEAR)
        final_ink=cave_ink(image.crop((749,498,829,526)))
        assert cave_number(final_ink,0)==expected['current'] and expected['terminal_ocr']=='Stone: 57'
        point=','.join(map(str,start['issued']['point']))
        missing,matching,changed,readable=[],[],[],set()
        with ZipFile(folder/'regions.zip') as archive:
            regions=Regions(archive)
            for j in range(i+1,len(rows)):
                r=rows[j]
                assert r['tool']=='skip' and accepted(rows[j-1],r)
                tile,hud,_=r['regions'][point]
                value=regions.stone(hud)
                if value is None:
                    missing.append(r['frame'])
                else:
                    readable.add(value)
                if cave_ink(regions.image(hud,(80,28))).tobytes()==final_ink.tobytes():
                    matching.append(r['frame'])
                seen,votes=regions.tile(tile)
                if seen!=start['issued']['kind'] and votes.count(start['issued']['kind'])<3:
                    changed.append(r['frame'])
        assert missing==matching and len(missing)==expected['unreadable']==expected['same_terminal_ink']
        assert len(rows)-i-1==expected['count'] and sorted(readable)==expected['readable']
        assert missing[0]==expected['first_unreadable'] and changed[:2]==expected['tile_change']
        assert matching[:2]==changed[:2] and changed[1]-changed[0]==start['cadence']
        assert (changed[1]-start['frame'])/20<=5.6 and start['issued']['stone']<57


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write-results',action='store_true')
    parser.add_argument('--first-purchase',action='store_true',help='Replay just the matched missed purchase.')
    args=parser.parse_args()
    if args.first_purchase:
        first_purchase()
        raise SystemExit(0)
    computed=result()
    if args.write_results:
        (HERE/'results.json').write_text(json.dumps(computed,indent=2)+'\n')
    else:
        assert computed==read(HERE/'results.json')
        integration(computed['selected'])
        prior_terminal()
        assert {name:tail_evidence(name) for name in PARENTS}==read(HERE/'terminal-balances.json')
    print(json.dumps(computed['runs'],indent=2))
    print('Selected',computed['selected'])
