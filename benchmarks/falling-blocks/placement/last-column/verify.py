"""Join the organizer's action receipts to the pictured columns and reconstructed rows."""
import json
from pathlib import Path
import sys
from types import SimpleNamespace

from probe import content, players, probe

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'rotation'))
from check import game
from measure import board
from rotations import Pose, acknowledged, clockwise, contiguous, normalized
sys.path.insert(0, str(HERE.parent/'double-descent'))
from first_landing import recorded_piles, compare_landings


def opening_poses(files, timeline, seen, size):
    for tick in sorted(timeline):
        if tick in seen:
            break
        cells, ended = board(files['pictures/'+timeline[tick]+'.jpg'], size)
        if ended or len(cells)>4 or any(y==19 for y,_ in cells):
            break
        if len(cells)==4 and contiguous(cells):
            seen[tick]=Pose(normalized(cells), min(c for _,c in cells), min(r for r,_ in cells), frozenset())


def first_pieces(poses, count=6):
    shapes=[]
    last=None
    for tick in sorted(poses):
        pose=poses[tick]
        if pose.pile==last:
            continue
        last=pose.pile
        rotations=[pose.shape]
        for _ in range(3):
            rotations.append(clockwise(rotations[-1]))
        shapes.append(min(rotations))
        if len(shapes)==count:
            break
    return shapes


def trace_actor(files, actor, turns, poses):
    records=json.loads(files['pictures.json'])
    info=records[0]['info']
    driver=actor.BlockPlayer(actor.block_keys(info['controls'],info['description']))
    plan=actor.placement
    measured=None
    def measure(piece,pile,width,height):
        nonlocal measured
        answer=plan(piece,pile,width,height)
        if answer:
            measured=(actor.normalize(piece), frozenset(pile), min(x for x,y in piece),
                      min(y for x,y in piece), *answer)
        return answer

    actor.placement=measure
    previous=None
    opportunities={}
    try:
        for packet in records:
            f=packet['frame']
            turn=turns[f]
            measured=None
            obs=SimpleNamespace(frame=f,elapsed_s=packet['seconds'],info=info,held=packet['held'],
                                last_action=turn['previous'],image=files['pictures/'+packet['image']+'.jpg'])
            assert driver.decide(obs)==(turn['tool'],turn['params']), f
            old,previous=previous,measured
            prev=turns.get(f-4)
            if old is None or measured is None or not prev or not acknowledged(prev,turn):
                continue
            shape,pile,x,y,rotation,target=measured
            if rotation or abs(target-x)!=1 or old[4:]!=(0,target) or old[:3]!=(shape,pile,x) or not 0<=y-old[3]<=1:
                continue
            key='ArrowRight' if target>x else 'ArrowLeft'
            if prev['key']!=key or packet['held']['keys']!=[key] or packet['held']['buttons']:
                continue
            observation=dict(frame=f, column=x,target=target,key=key,requested=turn['tool'], requested_key=turn['key'])
            opportunities[f]=observation
            path=[poses.get(t) for t in range(f,f+9)]
            next_turn=turns.get(f+4)
            if (not next_turn or next_turn['key'] in ('ArrowRight','ArrowLeft','ArrowUp')
                    or not all(p is not None for p in path)):
                continue
            if any(p.shape!=path[0].shape or p.pile!=path[0].pile for p in path) or path[0].left!=x:
                continue
            columns=[p.left for p in path]
            observation['columns']=columns
            observation['reached']=target in columns
            observation['passed_target']=any((col-target)*(target-x)>0 for col in columns)
    finally:
        actor.placement=plan
    return opportunities


def paired(old, new):
    a, old_turns, old_trace, old_piles = old
    b, new_turns, new_trace, new_piles = new
    assert a['seed']==b['seed'] and a['opening']==b['opening']
    assert a['first_six_shapes']==b['first_six_shapes'] and len(a['first_six_shapes'])==6
    fork=None
    for f in sorted(old_turns.keys() & new_turns.keys()):
        l,r=old_turns[f],new_turns[f]
        if (l['tool'],l['params'])==(r['tool'],r['params']):
            continue
        first, second=old_trace.get(f),new_trace.get(f)
        matched=l['image_sha256']==r['image_sha256']
        fork=dict(frame=f,matching_picture=matched,installed_picture=l['image_sha256'],trial_picture=r['image_sha256'],
                  installed=first,trial=second,old_request=[l['tool'],l['params']],new_request=[r['tool'],r['params']])
        break
    witnessed=bool(fork and fork['matching_picture'] and fork['installed'] and fork['trial']
                   and fork['installed'].get('passed_target') and fork['trial'].get('reached')
                   and fork['trial'].get('passed_target') is False and fork['installed']['target']==fork['trial']['target'])
    landing = None
    if witnessed:
        def after(piles):
            return next(((n,r) for n,r in sorted(piles.items()) if r['frame']>fork['frame']), (None,None))
        i, left = after(old_piles)
        j, right = after(new_piles)
        if left and right and i == j:
            landing = dict(piece=i,installed_frame=left['frame'],candidate_frame=right['frame'],
                           same_pile=left['pile']==right['pile'],installed_holes=left['holes'],candidate_holes=right['holes'])
    return dict(next_confirmed_landing=landing,first_different_landing=compare_landings(old_piles,new_piles),
                row_difference=b['rows']-a['rows'], first_different_request=fork,
                witnessed_prevented_overshoot=witnessed,
                survival=(b['game_over'] is None or (a['game_over'] is not None and b['game_over']['frame']>=a['game_over']['frame'])))


def verify(folder):
    meta=json.loads((HERE/'builds.json').read_bytes())
    protocol=json.loads((HERE/'protocol.json').read_bytes())
    identity=dict(previous=meta['installed'],candidate=meta['candidate'],previous_module=meta['original_module'],
                  candidate_module=meta['candidate_module'],agent='c1958fcd85860193ea9dffba9bdb42622a6647169e7d190c8135a7993dac9943')
    result={}
    pairs={}
    with players() as (installed, candidate):
        for host in ('mac','linux'):
            data=[]
            for name,agent in [('installed',installed),('candidate',candidate)]:
                archive=folder/(host+'-'+name+'.tar.xz')
                setting=dict(id=protocol['game'], info=protocol['info'],day=protocol['day'])
                s,(turns,timeline,seen)=game(setting,'previous' if name=='installed' else name,archive,identity,180)
                files=content(archive)
                receipt=json.loads(files['practice.json'])
                assert receipt.get('practice_seed_salt')==protocol['salt'][host]
                opening_poses(files,timeline,seen,setting['info']['viewport'])
                s['first_six_shapes']=first_pieces(seen)
                events=trace_actor(files,agent,turns,seen)
                s['last_column_events']=list(events.values())
                s['last_column_overshoots']=sum(e.get('passed_target',False) for e in events.values())
                s['trackable_opportunities']=sum('columns' in e for e in events.values())
                result[host+'-'+name]=s
                data.append((s,turns,events,recorded_piles(archive,s)))
            pairs[host]=paired(*data)
    a,b=result['mac-installed'],result['linux-installed']
    assert a['seed']!=b['seed'] and a['first_six_shapes']!=b['first_six_shapes']
    passed=(all(s['control_delivery_passed'] and not s['unresolved_clears'] and s['replies']==899 for s in result.values())
            and all(p['row_difference']>0 and p['survival'] for p in pairs.values())
            and sum(p['row_difference'] for p in pairs.values())>=2
            and any(p['witnessed_prevented_overshoot'] for p in pairs.values()))
    return dict(archived_replay=probe(),games=result,pairs=pairs,gameplay_gate=passed)


if __name__=='__main__':
    print(json.dumps(verify(HERE),indent=2))
