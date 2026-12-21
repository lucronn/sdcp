"""Reconstruct the two notebooks' October game and read the original pictures at their fork."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
FORK = 3332
LAST = 3552


def libraries(public, source):
    common = public / 'benchmarks/practice-score-references/flower-retries'
    prior = common / 'exit-charge/second-arrow/spare-charge'
    sys.path[:0] = [str(source.resolve()), str(prior), str(common)]
    return prior


def sheet(rows, frame):
    row = rows[frame // 4 - 1]
    assert row['frame'] == frame
    return row


def battery_after(rows):
    """A previously visible battery disappears under the player as the charge counter rises."""
    for frame in range(FORK + 4, LAST + 1, 4):
        previous, current = sheet(rows, frame-4), sheet(rows, frame)
        old, new = previous.get('maze_tiles'), current.get('maze_tiles')
        a, b = previous.get('hud'), current.get('hud')
        if not old or not new or not a or not b or '@' not in new:
            continue
        if (a['floor']==b['floor']==25 and b['nutrients']==a['nutrients'] and b['battery']>a['battery']
                and old[new.index('@')]=='b' and new.count('b')==old.count('b')-1):
            return dict(before=frame-4, frame=frame, seconds=current['seconds'], before_charge=a['battery'],
                        charge=b['battery'], tile=new.index('@'))
    return None


def inspect(raw_parent, raw_short, raw_trial, identities, movies, originals):
    from agent import dungeon_scene
    from score import compare, read, score
    from video import geometry, verify_score_frame

    before, parent = score(raw_parent, identities['parent'], '2026-10-03', 600)
    shorter, control = score(raw_short, identities['parent'], '2026-10-03', 190)
    after, trial = score(raw_trial, identities['candidate'], '2026-10-03', 600)
    assert len({read(d/'practice.json')['seed'] for d in (raw_parent, raw_short, raw_trial)}) == 1
    short = compare(parent, control)
    assert short['matching_prefix'] == short['compared'] == len(control) == 949
    changed = compare(parent, trial)
    assert changed['matching_prefix'] == 832 and changed['first_different_control'] == FORK
    assert changed['first_different_picture'] is None or changed['first_different_picture'] > FORK
    fork = sheet(trial, FORK)
    assert fork['image_sha256']==sheet(control,FORK)['image_sha256']
    assert fork['params'].get('key')=='ArrowLeft' and sheet(control,FORK)['params'].get('key')=='ArrowDown'
    accepted = sheet(trial,FORK+4)['previous']
    assert accepted['tool']=='press_key' and accepted['ok'] and not any(accepted.get(k) for k in ('error','refused','dropped','replaced'))
    event = battery_after(trial)
    parent_event = battery_after(control)
    rejoined=depleted=None
    divergent=changed['first_different_picture']
    if divergent is not None:
        for frame in range(divergent+4,LAST,4):
            a,b=sheet(control,frame),sheet(trial,frame)
            if a['image_sha256']!=b['image_sha256'] or (a['tool'],a['params'])!=(b['tool'],b['params']):
                continue
            hud=b.get('hud')
            if not hud or hud['floor']!=25:continue
            if rejoined is None and sheet(control,frame+4)['image_sha256']==sheet(trial,frame+4)['image_sha256']:
                rejoined=dict(frame=frame,seconds=b['seconds'],delay_s=(frame-FORK)/20,sha256=b['image_sha256'])
            if hud['battery']==0:
                depleted=dict(frame=frame,seconds=b['seconds'],score=hud['score'],sha256=b['image_sha256'])
                break
    best = max((a['peak'] for a in read(raw_trial/'practice.json')['maze_attempts'] if a.get('peak')),key=lambda p:p['score'])
    verify_score_frame(movies/'october.mp4',best,(raw_trial/best['image']).read_bytes())
    for label, rows, pickup in [('october-control',control,parent_event),('october',trial,event)]:
        movie = movies/(label+'.mp4')
        assert geometry(movie)==(960,600,len(rows),'5/1')
        with (movies/(label+'.jsonl')).open() as file:
            assert list(map(json.loads,file)) == [[r['frame'],r['seconds']] for r in rows]
        frames = {FORK,FORK+8}
        if pickup:
            frames.update((pickup['before'],pickup['frame']))
        for witness in (rejoined,depleted):
            if witness:frames.add(witness['frame'])
        for frame in frames:
            row=sheet(rows,frame)
            data=originals(label,frame)
            assert sha256(data).hexdigest()==row['image_sha256']
            board,hud=dungeon_scene(data)
            cells=row.get('maze_tiles') or row['maze_scene']['cells']
            assert ''.join(board)==cells and hud==row['hud']
            verify_score_frame(movie,dict(frame=frame,sha256=row['image_sha256']),data)
    return dict(before=before,after=after,short_control=shorter,control_prefix=short,
                comparisons=changed,decision=dict(frame=FORK,seconds=fork['seconds'],image=fork['image_sha256'],
                parent='ArrowDown',trial='ArrowLeft',hud=fork['hud'],accepted=accepted['ok']),
                first_refill=event,first_control_refill=parent_event,rejoined=rejoined,
                shared_depletion=depleted,peak=best,
                improved=after['best_score']>before['best_score'],met_reference=after['best_score']>=902)


def measure(study, public, source):
    prior = libraries(public,source)
    from bundles import restore
    from score import read, unpack
    base = prior/'october-control.tar.xz'
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        restore(public/'benchmarks/maze-last-return/october.tar.xz',root/'parent',base)
        restore(study/'october-camera.tar.xz',root/'control')
        restore(study/'october.tar.xz',root/'trial',base)
        unpack(study/'decision-pictures.tar.xz',root/'photos')
        def photo(label,frame):
            return (root/'photos'/label/f'{frame:05}.jpg').read_bytes()
        return inspect(root/'parent',root/'control',root/'trial',read(study/'identity.json'),study,photo)


def check_comparison(study, result):
    from PIL import Image
    from video import check_pixels, geometry, screenshot
    pickup=result['first_refill']
    last=max(3404,pickup['frame']+12 if pickup else 3420)
    count=(last-FORK)//4+1
    movie=study/'two-routes.mp4'
    assert geometry(movie)==(1280,720,60+2*count,'10/1')
    for i in (0,8,count-1):
        panels=screenshot(movie,0 if i==0 else 2+i/5,(1280,720))
        for x,label in ((42,'october-control'),(662,'october')):
            full=screenshot(study/(label+'.mp4'),(FORK//4-1+i)/5,(960,600))
            check_pixels(full.resize((576,360),Image.Resampling.LANCZOS),panels.crop((x,275,x+576,635)))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--study',type=Path,default=HERE)
    parser.add_argument('--public',type=Path,default=HERE.parents[1])
    args=parser.parse_args()
    report=measure(args.study.resolve(),args.public.resolve(),args.source.resolve())
    assert report==json.loads((args.study/'october-result.json').read_bytes())
    check_comparison(args.study,report)
    print('October bests:',report['before']['best_score'],report['after']['best_score'],'observed pickup:',report['first_refill'])
