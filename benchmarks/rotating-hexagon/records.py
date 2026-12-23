"""Read the original organizer outputs and the last pictured score in each puzzle."""
import argparse
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
import polars as pl

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_bytes())


def save(path, value):
    path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')


def timeline(folder):
    packets = read(folder/'pictures.json')
    frames = {}
    for packet in packets:
        for seconds, key in packet['recent']:
            tick = round(seconds*20)
            assert frames.setdefault(tick,key) == key
        assert frames[packet['frame']] == packet['image']
    return packets, frames


def photo(objects,key):
    data = (objects/(key+'.jpg')).read_bytes()
    assert sha256(data).hexdigest() == key
    return Image.open(BytesIO(data)).convert('RGB')


def closing_crop(picture):
    w,h = picture.size
    return picture.crop((w//2-54,h//2-26,w//2+54,h//2+26))


def sheet(root, paths, output):
    canvas = Image.new('RGB',(920,120*((len(paths)+1)//2)), '#f6f3e9')
    draw = ImageDraw.Draw(canvas)
    for i, name in enumerate(paths):
        _,frames = timeline(root/name)
        key = frames[max(frames)]
        crop = closing_crop(photo(root/'pictures',key))
        left,top = (i%2)*460,(i//2)*120
        draw.text((left+12,top+14), name.replace('/',' · '),fill='#182b25',font=ImageFont.load_default(size=18))
        draw.text((left+12,top+54), sha256(crop.tobytes()).hexdigest()[:12],fill='#4c6258',font=ImageFont.load_default(size=18))
        canvas.paste(crop,(left+287,top+35))
    canvas.save(output)


def result(root, name, identities, labels, seeds):
    host,course,role = name.split('/')
    folder = root/name
    receipt = read(folder/'practice.json')
    official, = read(folder/'gga_run_details.json')['per_game_results']
    row, = pl.read_parquet(folder/'submission.parquet').to_dicts()
    packets, frames = timeline(folder)
    controls = [json.loads(line) for line in (folder/'turns.jsonl').read_bytes().splitlines()]
    assert len(controls) == len(packets) == receipt['steps']
    assert receipt['notebook_sha256'] == identities[role]['notebook'] and receipt['source_sha256'] == identities[role]['agent']
    assert receipt['practice_date'] == seeds[course]['day'] and receipt['practice_seed_salt'] == seeds[course]['salt']
    assert row == receipt['gateway_row'] and official['score'] == receipt['raw_score'] and official['seed'] == receipt['seed']
    assert not {'game_id','genre','title'}.intersection(packets[0]['info'])
    votes = Counter()
    acknowledgments = []
    commands = []
    for index,(packet,turn) in enumerate(zip(packets,controls,strict=True)):
        assert packet['frame'] == turn['frame']
        tool,params = turn['tool'],turn['params']
        votes[tool] += 1
        if tool == 'skip':
            continue
        assert tool in ('press_key','click')
        ack = controls[index+1]['previous'] if index+1<len(controls) else None
        if ack and ack['tool'] == tool and ack['ok']:
            acknowledgments.append(ack['run_frame'])
        commands.append(dict(frame=turn['frame'],tool=tool,params=params))
    opened = frames[min(frames)]
    changed = next((tick for tick,key in sorted(frames.items()) if key != opened),None)
    final = frames[max(frames)]
    crop = sha256(closing_crop(photo(root/'pictures',final)).tobytes()).hexdigest()
    score = labels[crop]
    assert (score is None and final==opened) or type(score) is int
    complete = (list(frames)==list(range(1,597)) and [r['frame'] for r in controls]==list(range(4,600,4))
                and receipt['game_s']==30 and official['status']=='ok' and official['picture_stats']['drawn']==600
                and official['cadence_stats']['replies']==149 and receipt['wall_capped_s'] is None
                and not any((receipt['dropped'],receipt['refused'],receipt['agent_errors'],official['action_errors'])))
    return dict(host=host,course=course,role=role,seed=receipt['seed'],notebook=receipt['notebook_sha256'],
                complete=complete,drawn=official['picture_stats']['drawn'],decisions=len(controls),delivered=len(frames),
                distinct_pictures=len(set(frames.values())),first_changed_frame=changed,tools=dict(votes),commands=commands,
                acknowledged=acknowledgments,final_frame=max(frames),closing_picture=final,score_crop=crop,
                pictured_score=score,raw_score=official['score'],written_score=row['score'])


def measure(root):
    inventory = read(root/'index.json')
    for rel, digest in inventory['files'].items():
        assert sha256((root/rel).read_bytes()).hexdigest() == digest
    objects = root/'pictures'
    assert {p.stem for p in objects.glob('*.jpg')} == set(inventory['pictures'])
    for key in inventory['pictures']:
        assert sha256((objects/(key+'.jpg')).read_bytes()).hexdigest() == key
    opening = read(HERE/'builds.json')
    identities = dict(release=opening['release'],start=opening['trial'],steering=read(HERE/'turns/builds.json')['trial'])
    labels = read(HERE/'score-labels.json')
    seeds = read(HERE/'turns/courses.json')
    runs = {name:result(root,name,identities,labels,seeds) for name in inventory['runs']}
    assert {r['score_crop'] for r in runs.values()} == set(labels)
    groups = {}
    for name,row in runs.items():
        if row['role'] != 'steering':
            continue
        baseline = name.rsplit('/',1)[0]+'/start'
        control = runs[baseline]
        assert row['seed'] == control['seed']
        _,a = timeline(root/baseline)
        _,b = timeline(root/name)
        common = sorted(a.keys() & b.keys())
        first = next((k for k in common if a[k]!=b[k]),None)
        groups[name.rsplit('/',1)[0]]=dict(start=control['pictured_score'],steering=row['pictured_score'],
                                          first_different_picture=first,shared_opening=a[min(a)]==b[min(b)])
    opened = [(name,timeline(root/name)[1]) for name in runs if name.startswith('mac/') and name.endswith('/start')]
    assert len(opened)==4 and len({r['seed'] for r in runs.values() if r['host']=='mac' and r['role']=='start'})==4
    assert all(any(left[k]!=right[k] for k in left.keys() & right.keys()) for i,(_,left) in enumerate(opened) for _,right in opened[i+1:])
    return dict(runs=runs,pairs=groups)


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('recordings',type=Path)
    parser.add_argument('--sheet',type=Path)
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    if args.sheet:
        sheet(args.recordings,read(args.recordings/'index.json')['runs'],args.sheet)
    else:
        values=measure(args.recordings.resolve())
        if args.check:
            assert values==read(HERE/'results.json')
        else:
            save(HERE/'results.json',values)
        print(values['pairs'])
