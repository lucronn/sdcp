"""Reconcile photographed standings and new boards with original organizer receipts."""
from argparse import ArgumentParser
from collections import Counter
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
CENTERS = {960: ((320,480,640),(252,412,572)), 440: ((82,220,357),(255,392,528)),
           800: ((240,400,560),(213,373,533)), 390: ((74,195,315),(282,403,524))}


def read(path):
    return json.loads(path.read_bytes())


def board_layout(study,name):
    source=study/'layout-readings.json'
    if not source.is_file():
        return None
    row=read(source)[name.rsplit('-',1)[0]]
    return () if row is None else (tuple(row['board_x']),tuple(row['board_y']))


@lru_cache(maxsize=4096)
def traits(path,layout=None):
    data = path.read_bytes()
    assert sha256(data).hexdigest() == path.stem
    with Image.open(path) as photo:
        image = photo.convert('RGB')
    w, h = image.size
    # The result banner extends to both edges beyond the grid and darkens the background.
    panel = all(image.getpixel((x,h//2))[1] - image.getpixel((x,h//10))[1] > 14 for x in (2,w-3))
    if panel:
        return True,False
    if layout == ():
        return False,False
    xs,ys = layout or CENTERS[w]
    # Check all nine blue cell faces before checking the interior for played marks.
    faces = [image.getpixel((x-31,y-31)) for y in ys for x in xs]
    if any(max(abs(v-base) for v,base in zip(rgb,(31,53,64))) > 10 for rgb in faces):
        return False,False
    for y in ys:
        for x in xs:
            pixels = image.crop((x-36,y-36,x+37,y+37)).resize((25,25))
            for r,g,b in zip(*[iter(pixels.tobytes())]*3):
                if (g > 125 and b > 100 and g-r > 55) or (r > 160 and g > 96 and r-b > 80):
                    return False,False
    return False,True


def photo_windows(path,layout=None):
    frames = read(path/'pictures.json')
    groups = []
    blanks = []
    new_board = True
    for frame in frames:
        for t, key in frame['recent']:
            panel, blank = traits(path/'pictures'/(key+'.jpg'),layout)
            if panel:
                if new_board:
                    groups.append([])
                    new_board = False
                groups[-1].append((t,key))
            elif blank:
                blanks.append(t)
                new_board = True
    return groups, blanks


def representatives(path,layout=None):
    groups, blanks = photo_windows(path,layout)
    rows = []
    for group in groups:
        key = Counter(k for _,k in group).most_common(1)[0][0]
        rows.append(dict(first=group[0][0],last=group[-1][0], samples=len(group),
                         picture=key, seconds=next(t for t,k in group if k==key)))
    return rows, blanks


def episode(root, name, review, study, settings, original_brief=None):
    path = root/name
    timing = read(path/'practice.json')
    raw = read(path/'gga_run_details.json')['per_game_results'][0]
    frames = read(path/'pictures.json')
    actions = [json.loads(line) for line in (path/'turns.jsonl').read_bytes().splitlines()]
    role = name.rsplit('-',1)[1]
    builds = study.parent if original_brief else study
    assert timing['notebook_sha256'] == read(builds/'builds.json')[role]['notebook']
    assert not {'game_id','title','genre'}.intersection(frames[0]['info'])
    info=frames[0]['info']
    assert [info['width'],info['height']]==settings['viewport']
    if original_brief:
        assert all(info[k]==original_brief[k] for k in ('controls','description'))
    else:
        assert 'Next Round' in info['controls']
    game_seconds = 20 if original_brief else 60
    due_frames = game_seconds * 20
    due_replies = due_frames // 4 - 1
    assert timing['practice_date']==settings['day'] and timing['practice_seed_salt']==settings['salt']
    cadence = raw['cadence_stats']
    assert len(frames) == len(actions) == raw['steps'] == cadence['replies'] == due_replies
    assert raw['status']=='ok' and raw['elapsed_s']==game_seconds and raw['picture_stats']['drawn']==due_frames
    assert not any(cadence.get(k) for k in ('refused','dropped','replaced','relaunches','reloads'))
    assert not any((raw['action_errors'],raw['dropped'],raw['render_stats']['input_timeouts'],
                    raw['render_stats']['wall_capped_s'],timing['agent_errors']))
    clicks = []
    for i, (f,a) in enumerate(zip(frames,actions,strict=True)):
        assert f['frame']==a['frame']==(i+1)*4 and a['image_sha256']==f['image']
        assert [round(t*20) for t,_ in f['recent']]==list(range(f['frame']-3,f['frame']+1))
        assert f['recent'][-1][1]==f['image'] and a['tool'] in ('skip','click')
        if i:
            ack=a['previous']
            assert ack['tool']==actions[i-1]['tool'] and ack['ok'] is True
            assert not any(ack.get(k) for k in ('error','dropped','replaced','notice'))
        if a['tool']=='click':
            clicks.append(a)
    assert len(actions)-len(clicks)==cadence['skipped']
    layout=board_layout(study,name)
    panels,blank_times=representatives(path,layout)
    assert len(review)==len(panels)
    counts=[0,0,0]
    for row, pictured in zip(panels,review,strict=True):
        assert pictured['picture']==row['picture'] and row['samples']>=2
        score=pictured['score']
        difference=[new-old for new,old in zip(score,counts,strict=True)]
        assert sorted(difference)==[0,0,1]
        row.update(score=score,outcome=('win','draw','loss')[difference.index(1)])
        counts=score
    transitions=[c for c in clicks if traits(path/'pictures'/(c['image_sha256']+'.jpg'),layout)[0]]
    for entry in panels:
        button_clicks=[c for c in transitions if entry['first']<=c['seconds']<=entry['last']]
        assert len(button_clicks)<=1
        for click in button_clicks:
            x, y=click['params']['x'], click['params']['y']
            with Image.open(path/'pictures'/(click['image_sha256']+'.jpg')) as im:
                samples=[im.getpixel((x+dx,y+dy)) for dx in (-12,12) for dy in (-9,9)]
                assert sum(r>140 and g>80 and r-b>70 for r,g,b in samples)>=2
    for first, later in zip(panels,panels[1:]):
        chosen=[c for c in transitions if first['first']<=c['seconds']<=first['last']]
        assert len(chosen)==1 and any(first['last'] < t < later['first'] for t in blank_times)
    original = {}
    if original_brief and panels:
        start = panels[0]['first']
        later = [a for a in actions if a['seconds'] >= start]
        original = dict(decisions_after_result=len(later),clicks_after_result=sum(a['tool']=='click' for a in later),
                        last_camera_s=actions[-1]['seconds'])
    return dict(**original,wins=counts[0],draws=counts[1],losses=counts[2],completed=sum(counts),decisions=len(actions),
                clicks=len(clicks),next_round_clicks=len(transitions),frames_drawn=raw['picture_stats']['drawn'],
                results=panels)


def report(root,study=HERE):
    config=read(study/'cases.json')
    layouts=config['cases']
    original=read(HERE.parent/'first-release/pictures.json')[0]['info'] if config.get('single_round') else None
    reviews=read(study/'standings.json')
    cases={}
    for case,settings in layouts.items():
        for role in settings['order']:
            name=case+'-'+role
            cases[name]=episode(root,name,reviews[name],study,settings,original)
    if original:
        passed=all(cases[v+'-trial']['wins']==cases[v+'-trial']['completed']==1
                   and cases[v+'-trial']['clicks_after_result']==0 for v in layouts)
        return dict(passed=passed,cases=cases)
    passed=all(cases[v+'-trial']['completed']>=3 and cases[v+'-trial']['losses']==0 and
               cases[v+'-trial']['completed']>cases[v+'-release']['completed'] for v in layouts)
    return dict(passed=passed,cases=cases)


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('originals',type=Path)
    parser.add_argument('--study',type=Path,default=HERE)
    args=parser.parse_args()
    print(json.dumps(report(args.originals,args.study),indent=2))
