"""Reconcile each first attempt from the organizer files, original JPEGs, and receipts."""
from hashlib import sha256
from io import BytesIO
from itertools import pairwise
import json
from pathlib import Path
from runpy import run_path
import sys

from PIL import Image
import polars as pl

HERE = Path(__file__).resolve().parent
BASE = run_path(str(HERE.parent/'late-return/verify_run.py'))
read_picture, counters, walking_distances = (BASE[name] for name in ('read_picture','counters','walking_distances'))
stationary_exit_charge=BASE['stationary_exit_charge']
PARENT='60f602b23de6fa50508956c14d3b3cd02a1b34175a3beaa9e8f4fa1837fdb393'
INSTALLED='f19c42c1d3eff8984ef680569f0da0e6548f3e8a57d96862e923ef924764d734'
OFFSETS={'ArrowRight':1,'ArrowLeft':-1,'ArrowUp':-30,'ArrowDown':30}


def summary(files, identity, day='2026-11-11'):
    run, rows = BASE['check_game'](files,identity,10,day)
    slots=set(range(4,12000,4))
    assert run['game_s']==600 and set(rows)<=slots
    result,=json.loads(files['gga_run_details.json'])['per_game_results']
    cadence=result['cadence_stats']
    assert cadence['replies']==result['steps']==len(rows)
    assert result['score']==run['raw_score']
    output, = pl.read_parquet(BytesIO(files['submission.parquet'])).to_dicts()
    assert output['game_id']=='blarglike' and output['score']==run['gateway_row']['score']
    maximum=run['displayed_peak']
    jpeg=files['best.jpg']
    assert sha256(jpeg).hexdigest()==rows[maximum['frame']]['image_sha256']
    with Image.open(BytesIO(jpeg)) as image:hud=counters(image.convert('RGB'))
    assert hud==rows[maximum['frame']]['hud'] and all(maximum[k]==v for k,v in hud.items())
    assert maximum['score']==max(r['hud']['score'] for r in rows.values() if r.get('hud'))
    life=run['maze_attempts'][0]
    peak=BASE['checked_point'](files,life['peak'],rows)
    end=BASE['checked_point'](files,life['depletion'],rows) if life['depletion'] else None
    room_entries={}
    for f,row in rows.items():
        if end and f>end['frame']:break
        h=row.get('hud')
        if not h or not 11<=h['floor']<=16 or h['floor'] in room_entries:continue
        floor=h['floor']
        entry_picture=files.get(f'first-room-{floor}.jpg')
        if entry_picture:
            assert sha256(entry_picture).hexdigest()==row['image_sha256']
            with Image.open(BytesIO(entry_picture)) as image:
                assert counters(image.convert('RGB'))==h
        room_entries[floor]=dict(frame=f,**h,original_jpeg=bool(entry_picture))
    missing=sorted(slots-set(rows))
    bad=[b['frame'] for a,b in pairwise(rows.values()) if not BASE['receipt'](b,a)]
    errors=[r['frame'] for r in rows.values() if r.get('agent_error')]
    assert len(errors)==run['agent_errors']
    crossing=next((t for t in run['floor_transitions'] if (t['old_floor'],t['new_floor'])==(13,14)
                   and t['first_new_frame']<=(end['frame'] if end else max(rows))),None)
    entry=None
    if crossing:
        f=next(f for f,r in rows.items() if f>=crossing['first_new_frame'] and (r.get('hud') or {}).get('floor')==14)
        assert not end or f<=end['frame']
        entry=dict(frame=f,**rows[f]['hud'])
        if 'first-room-14.jpg' in files:
            found=files['first-room-14.jpg']
            assert sha256(found).hexdigest()==rows[f]['image_sha256']
            with Image.open(BytesIO(found)) as pic: assert counters(pic.convert('RGB'))==rows[f]['hud']
    organizer_errors={k:result[k] for k in ('action_errors','dropped')}
    for key in ('refused','replaced','dropped'):
        organizer_errors['cadence_'+key]=cadence[key]
    stats=dict(game_seconds=run['game_s'],turns=len(rows),scheduled=len(slots),missing=missing,bad_receipts=bad,
               errors=errors,dropped=run['dropped'],refused=run['refused'],capped=run['wall_capped_s'] is not None,
               organizer_errors=organizer_errors,organizer_reading=result['score'],practice_output=output['score'],
               clean=not(missing or bad or errors or run['dropped'] or run['refused'] or
                         run['wall_capped_s'] is not None or any(organizer_errors.values())),
               peak=dict(frame=maximum['frame'],seconds=maximum['seconds'],**hud),
               first_life=dict(peak=peak,depletion=end,entry_floor_14=entry,room_entries=room_entries),
               lives=len(run['maze_attempts']))
    return stats,run,rows


def first_difference(old, new):
    for f in range(4,12000,4):
        a,b=old.get(f),new.get(f)
        if not a or not b:
            return dict(frame=f,common_prefix=f//4-1,reference_delivered=bool(a),trial_delivered=bool(b))
        if (a['image_sha256'],BASE['choice'](a))!=(b['image_sha256'],BASE['choice'](b)):
            return dict(frame=f,common_prefix=f//4-1,same_picture=a['image_sha256']==b['image_sha256'],
                        reference_action=BASE['choice'](a),trial_action=BASE['choice'](b))
    return None


def fork_trace(old, new, files):
    difference=first_difference(old,new)
    if difference is None:
        return dict(common_prefix=2999,frame=None)
    first=difference['frame']
    same=first in old and first in new and old[first]['image_sha256']==new[first]['image_sha256']
    if not same:
        return dict(frame=first,common_prefix=first//4-1,common_picture=False)
    a,b=old[first],new[first]
    assert a['tool']==b['tool']=='press_key' and a['key']!=b['key']
    pic=files[f'branch-{first}.jpg']
    assert sha256(pic).hexdigest()==a['image_sha256']
    board,hud=read_picture(BytesIO(pic))
    assert board==a['maze_tiles']==b['maze_tiles'] and hud==a['hud']==b['hud']
    player=board.index('@')
    def reserve_after(key):
        dest=player+OFFSETS[key]
        assert board[dest]=='.' and abs(dest%30-player%30)<=1
        grid=list(board.replace('f','.'));grid[player]='.';grid[dest]='@'
        return stationary_exit_charge(''.join(grid),hud['battery']-1)
    next_row=new.get(first+4)
    accepted=bool(next_row and BASE['receipt'](next_row,b))
    moved=None
    for f in range(first+4,first+24,4):
        if f not in new or f'branch-{f}.jpg' not in files:break
        current=new[f]
        if not current.get('hud') or current['hud']['battery']==hud['battery']:continue
        raw=files[f'branch-{f}.jpg'];assert sha256(raw).hexdigest()==current['image_sha256']
        after,printed=read_picture(BytesIO(raw))
        assert printed==current['hud'] and printed['floor']==hud['floor']
        moved=dict(frame=f,expected_tile=player+OFFSETS[b['key']],pictured_tile=after.index('@'),**printed)
        break
    return dict(frame=first,seconds=b['seconds'],common_prefix=first//4-1,common_picture=True,
                image=a['image_sha256'],hud=hud,stairs_steps=walking_distances(board)['stairs'],
                current_reserve=stationary_exit_charge(board.replace('f','.'),hud['battery']),
                parent=a['key'],trial=b['key'],parent_reserve=reserve_after(a['key']),
                trial_reserve=reserve_after(b['key']),acknowledged=accepted,movement=moved)


def first_life_food(rows, depletion):
    last = {}
    for frame, row in rows.items():
        if depletion and frame > depletion['frame']:
            break
        hud = row.get('hud')
        if hud and hud['floor'] > 0 and hud['score'] == hud['floor'] * hud['nutrients']:
            last[hud['floor']] = hud['nutrients']
    return last


def food_difference(before, after):
    ranges = []
    for floor in sorted(before.keys() & after.keys()):
        change = after[floor] - before[floor]
        if ranges and ranges[-1]['last_floor'] == floor - 1 and ranges[-1]['difference'] == change:
            ranges[-1]['last_floor'] = floor
        else:
            ranges.append(dict(first_floor=floor, last_floor=floor, difference=change))
    return ranges


def compare(label):
    ident=json.loads((HERE/('2-id.json' if label=='two' else '3-id.json')).read_bytes())
    files=BASE['load_archive'](HERE/(label+'.tar.xz'))
    job=json.loads((HERE/(label+'.job.json')).read_bytes())
    assert (job['exit'],job['notebook'],job['label'],job['date'])==(0,ident['candidate'],label,'2026-11-11') and job['end_ns']>job['start_ns']
    assert job['host']=='mac'
    if label=='three':
        first_job=json.loads((HERE/'two.job.json').read_bytes())
        assert job['start_ns']>first_job['end_ns']
    trial,data,rows=summary(files,ident['candidate'])
    assert data['source_sha256']==ident['agent_sha256']
    controls={}
    trial_food=first_life_food(rows,trial['first_life']['depletion'])
    for name,path,identity in (('parent','november-trial',PARENT),('installed','november-selected',INSTALLED)):
        prior,pr,observations=summary(BASE['load_archive'](HERE.parent/'mac'/(path+'.tar.xz')),identity)
        assert pr['practice_date']==data['practice_date'] and pr['seed']==data['seed']
        assert pr['opening_layout']['walls']==data['opening_layout']['walls']
        controls[name]=dict(peak=prior['peak'],first_life=prior['first_life'],scheduled=prior['scheduled'],turns=prior['turns'],
                            score_difference=trial['peak']['score']-prior['peak']['score'],
                            first_difference=first_difference(observations,rows),
                            first_life_food_difference=food_difference(
                                first_life_food(observations,prior['first_life']['depletion']),trial_food))
        if name=='parent':
            fork=fork_trace(observations,rows,files)
    replay=json.loads((HERE/('trial-prefix.json' if label=='two' else 'three-prefix.json')).read_bytes())
    assert replay['notebook']==ident['candidate']
    expected_fork=(fork.get('image')==replay['board_image_sha256'] and fork.get('trial')==replay['action']
                   and fork.get('frame')==replay['frame'] and fork.get('common_prefix')==replay['prior_matching'])
    return dict(label=label,notebook=ident['candidate'],seed=data['seed'],date=data['practice_date'],
                fork=fork,result=trial,controls=controls,
                registered_fork_observed=expected_fork,
                recovered=bool(trial['first_life']['entry_floor_14'] and controls['parent']['score_difference']>0),
                matched_installed=trial['clean'] and controls['installed']['score_difference']>=0)


if __name__=='__main__':
    print(json.dumps(compare(sys.argv[1]),indent=2))
