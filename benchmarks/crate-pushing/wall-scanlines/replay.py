"""Compare the same warehouse pictures and complete participant callbacks in fresh processes."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
from time import thread_time_ns
from unittest.mock import patch

from PIL import Image

from games import HERE, CRATES, read


def file_data(root,host):
    pins=read(HERE/'original.json')['hosts'][host]
    for name,expected in pins.items():
        assert sha256((root/name).read_bytes()).hexdigest()==expected
    return read(root/'pictures.json'), [json.loads(v) for v in (root/'turns.jsonl').read_bytes().splitlines()]


def load_player(source,kit,role):
    pins=read(HERE/'builds.json')[role]
    for name,expected in dict(pins['files'],**{'agent.py':pins['agent']}).items():
        assert sha256((source/name).read_bytes()).hexdigest()==expected
    sys.path[:0]=[str(source),str(kit)]


def photos_for(root):
    photos={p.stem:p.read_bytes() for p in (root/'pictures').glob('*.jpg')}
    assert all(sha256(v).hexdigest()==k for k,v in photos.items())
    return photos


def callbacks(source,kit,root,host,role):
    load_player(source,kit,role)
    from agent import Agent
    from gga.protocol import Observation
    frames,turns=file_data(root,host)
    photos=photos_for(root)
    agent=Agent()
    finish=max(t['frame'] for t in turns if t['tool']=='press_key')+4
    assert finish==100 and [r['frame'] for r in turns]==list(range(4,600,4))
    costs=[]
    for p,t in zip(frames,turns,strict=True):
        assert p['frame']==t['frame'] and p['image']==t['image_sha256']
        obs=Observation(frame=p['frame'],elapsed_s=p['seconds'],
                        image=memoryview(photos[p['image']]).tobytes(),
                        frames=[(s,memoryview(photos[k]).tobytes()) for s,k in p['recent']],
                        info={**frames[0]['info'],'remaining_s':30-p['seconds']},
                        held=p['held'],last_action=t['previous'])
        start=thread_time_ns()
        action=agent.step(obs,None)
        costs.append(thread_time_ns()-start)
        assert (action.tool,action.params)==(t['tool'],t['params']),t['frame']
    return dict(first_ns=costs[0],active_ns=sum(costs[:finish//4]),whole_ns=sum(costs),per_turn_ns=costs)


def serialize(board,axes):
    if board is None:
        assert axes is None
        return None
    return [axes,board.stride,sorted(board.floor),sorted(board.goals),sorted(board.boxes),board.player]


def controls(jpeg):
    with Image.open(BytesIO(jpeg)) as original:
        image=original.convert('RGB')
    shifted=Image.new('RGB',image.size,'#222222')
    shifted.paste(image,(38,26))
    occluded=shifted.copy()
    occluded.paste('#222222',(image.width//3,image.height//5,image.width,image.height))
    larger=Image.new('RGB',(1211,943),'#222222')
    larger.paste(shifted,(10,10))
    for name,frame in [('shift',shifted),('size',larger),('stretched',shifted.resize((1211,943))),
                       ('occlusion',occluded),('blank',Image.new('RGB',image.size)),('return',image)]:
        stream=BytesIO()
        frame.save(stream,'JPEG',quality=90)
        yield name,stream.getvalue()


def observations(source,kit,root,host,role):
    load_player(source,kit,role)
    import crate_puzzle as crates
    frames,_=file_data(root,host)
    photos=photos_for(root)
    register=crates.WallRegistration() if role=='trial' else None
    if register:
        from change_scan import neutral_line_reader
        assert neutral_line_reader() is not None
    method='centers_from_lines' if register else 'wall_centers'
    def analyze(jpeg):
        b,axes=crates.read_board(jpeg,registration=register) if register else crates.read_board(jpeg)
        return serialize(b,axes)
    readings={}
    receipts=[]
    last=None
    with patch.object(crates,method,wraps=getattr(crates,method)) as analyze_axis:
        for packet in frames:
            for when,key in packet['recent']:
                old_count=analyze_axis.call_count
                if key!=last:
                    current=analyze(photos[key]);last=key
                    assert key not in readings or readings[key]==current
                    readings[key]=current
                receipts.append([round(20*when),key,analyze_axis.call_count-old_count])
    assert [r[0] for r in receipts]==list(range(1,597))
    archived_axes=sum(v[2] for v in receipts)
    others={}
    openings=CRATES/'walking-cost/openings'
    for p in sorted(openings.glob('*.jpg')):
        assert sha256(p.read_bytes()).hexdigest()==read(openings/'maps.json')[str(int(p.stem))]['jpeg_sha256']
        others[p.name]=analyze(p.read_bytes())
        assert others[p.name] is not None
    for name,data in controls((openings/'03.jpg').read_bytes()):
        others[name]=analyze(data)
    assert others['shift'][0]!=others['03.jpg'][0] and others['size'][0]!=others['shift'][0]
    assert others['stretched'] is None and others['blank'] is None and others['return'] is not None
    return dict(photos=readings,controls=others,receipts=receipts,axes_measured=archived_axes)


def check(sources,kit,root,host):
    def sample(role,mode):
        cmd=[sys.executable,__file__,'one',sources[role],kit,root,host,role,mode]
        return json.loads(subprocess.check_output(cmd))
    traces={r:sample(r,'trace') for r in sources}
    assert traces['previous']['photos']==traces['trial']['photos']
    assert traces['previous']['controls']==traces['trial']['controls']
    assert [v[:2] for v in traces['previous']['receipts']]==[v[:2] for v in traces['trial']['receipts']]
    runs={r:[] for r in sources}
    roles=('previous','trial')
    for i in range(7):
        for r in roles[::1 if i%2==0 else -1]:
            runs[r].append(sample(r,'cpu'))
    median_ms={r:{k:median(v[k+'_ns'] for v in row)/1e6 for k in ('first','active','whole')} for r,row in runs.items()}
    return dict(host=host,system=platform.system(),python=platform.python_version(),machine=platform.machine(),
                receipts={r:t['receipts'] for r,t in traces.items()},matched_photos=len(traces['trial']['photos']),
                matched_frames=596,matched_turns=149,control_names=list(traces['trial']['controls']),
                axes={r:t['axes_measured'] for r,t in traces.items()},median_ms=median_ms,runs=runs)


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    subs=parser.add_subparsers(dest='job',required=True)
    one=subs.add_parser('one')
    for name in ('source','kit','original'):one.add_argument(name,type=Path)
    one.add_argument('host');one.add_argument('role');one.add_argument('mode',choices=('trace','cpu'))
    all_=subs.add_parser('compare')
    for name in ('previous','trial','kit','original','output'):all_.add_argument(name,type=Path)
    all_.add_argument('host',choices=('mac','ubuntu'))
    args=parser.parse_args()
    if args.job=='one':
        fn=observations if args.mode=='trace' else callbacks
        print(json.dumps(fn(args.source,args.kit,args.original,args.host,args.role),separators=(',',':')))
    else:
        measured=check(dict(previous=args.previous,trial=args.trial),args.kit,args.original,args.host)
        args.output.write_text(json.dumps(measured,separators=(',',':'))+'\n')
        print(measured['median_ms'],measured['axes'],flush=True)
