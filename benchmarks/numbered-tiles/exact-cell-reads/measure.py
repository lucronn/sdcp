"""Time the frozen participants on all 81 original Linux puzzle observations."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
from time import perf_counter_ns, thread_time_ns
from urllib.request import Request, urlopen

WIRE_SHA = '73cb5a7adfc55544d8d6a1e328858a3adc4719aa09b0631ee1a27f59f40d93a6'
WIRE_ROOT = 'https://raw.githubusercontent.com/YohanJaya/generalist-gaming-agent/f610df2b725f7e4cbb3c44183455a10e7abed0c7/gga/'
WIRE_FILES = {'protocol.py':WIRE_SHA, 'lockstep.py':'070cd06303fc877f56c85b0a55d26cb6f3b56a390286b3a9aa216664e08640c2'}
CONTROLS = 'Click on a tile to slide it towards the hole.'
GOAL = 'Slide the tiles into numerical order from the top left, with the hole in the bottom right corner.'
FONT_NAMES = ('Arial.ttf','Arial Bold.ttf','Helvetica.ttc','LiberationSans-Regular.ttf','LiberationSans-Bold.ttf','DejaVuSans.ttf','DejaVuSans-Bold.ttf')

def digest(path):
    return sha256(path.read_bytes()).hexdigest()

def load(path):
    return json.loads(path.read_bytes())

def prepare_wire(root, source=None):
    package=root/'gga';package.mkdir(parents=True)
    for name,expected in WIRE_FILES.items():
        if source:
            content=(source.parent/name).read_bytes()
        else:
            with urlopen(Request(WIRE_ROOT+name,headers={'User-Agent':'SDCP contest protocol check'}),timeout=40) as f:
                content=f.read()
        if sha256(content).hexdigest()!=expected:
            raise ValueError(f'{name} differs from the original organizer kit')
        (package/name).write_bytes(content)
    (package/'__init__.py').write_bytes(b'')

def play(source, sdk, live, delivery, side):
    sys.path[:0]=[str(source),str(sdk)]
    from gga.protocol import Observation,tools
    from PIL import ImageFont
    import agent
    assert digest(sdk/'gga/protocol.py')==WIRE_SHA
    profile={}
    for name in FONT_NAMES:
        try:profile[name]=str(ImageFont.truetype(name,40).path)
        except OSError:profile[name]=None
    if sys.platform=='linux':assert not any(profile.values()),profile
    width={3:840,4:800}[side]
    progress=live/f'candidate-{side}'
    turns=[json.loads(x) for x in (progress/'turns.jsonl').read_bytes().splitlines()]
    trace=[json.loads(x) for x in (delivery/f'{side}x{side}.jsonl').read_bytes().splitlines()]
    pictures=[]
    for row,expected in zip(turns,trace,strict=True):
        assert all(row[k]==expected[k] for k in ('frame','jpeg','previous','seconds'))
        assert expected['exact'] and row['action']==expected['expected']
        picture=(progress/'pictures'/(row['jpeg']+'.jpg')).read_bytes()
        assert sha256(picture).hexdigest()==row['jpeg']
        pictures.append(picture)
    tracked=[]
    original=agent.OrderedPuzzle.decide
    def clocked(player,image,observation):
        started=thread_time_ns()
        value=original(player,image,observation)
        tracked.append(thread_time_ns()-started)
        return value
    agent.OrderedPuzzle.decide=clocked
    actor=agent.Agent()
    catalog=tools(width,700)
    info=dict(controls=CONTROLS,description=GOAL,width=width,height=700,fps=20,grid_frames=4)
    rows=[]
    for row,packet,jpeg in zip(turns,trace,pictures,strict=True):
        observation=Observation(jpeg,row['seconds'],info,held=packet['held'],last_action=row['previous'],frame=row['frame'])
        before=len(tracked)
        start=perf_counter_ns();cpu=thread_time_ns()
        answer=actor.step(observation,catalog)
        participant=thread_time_ns()-cpu;elapsed=perf_counter_ns()-start
        assert len(tracked)==before+1
        actual=dict(tool=answer.tool,params=answer.params)
        rows.append(dict(frame=row['frame'],jpeg=row['jpeg'],action=actual,match=actual==row['action'],
                         reader_ns=tracked[-1],participant_ns=participant,elapsed_ns=elapsed))
    return dict(fonts=profile,agent=digest(Path(agent.__file__)),wire=WIRE_SHA,rows=rows)

def benchmark(study, output, pairs, official_wire=None):
    browser=study.parent/'portable-digits/browser-regular'
    sys.path.insert(0,str(browser))
    from rebuild import build
    from profile_boards import measure
    from qualify import verify_archive_positions
    from score import score
    ids=load(study/'frozen.json')
    assert ids['parent']==load(browser/'frozen.json')['candidate']
    assert digest(study/'practice-source.tar.gz')==ids['source']
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        for role,folder in [('parent',browser),('candidate',study)]:
            build(folder/'practice-source.tar.gz',root/role,root/(role+'.ipynb'),ids[role])
            assert len(list((root/role).glob('*.so')))==6
        prepare_wire(root/'sdk',official_wire)
        empty=root/'empty';(empty/'fonts').mkdir(parents=True)
        bundle=browser/'debian-originals.tar.gz';assert digest(bundle)==load(browser/'results.json')['evidence_sha256']
        with tarfile.open(bundle) as t:t.extractall(root/'original',filter='data')
        if sys.platform=='linux':
            (root/'original-boards.tar.gz').symlink_to(browser.parent/'original-boards.tar.gz')
            (root/'frozen.json').write_bytes((study/'frozen.json').read_bytes())
            profile=measure(root,root/'parent.ipynb',root/'candidate.ipynb')
            assert verify_archive_positions(profile,root/'original-boards.tar.gz')
        else:profile=None
        environment=dict(os.environ,XDG_DATA_DIRS=str(empty),XDG_DATA_HOME=str(empty),PYTHONPATH='',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
        cases={}
        for side in [3,4]:
            results=[]
            for rep in range(pairs):
                pair={}
                order=['parent','candidate'] if rep%2==0 else ['candidate','parent']
                for role in order:
                    dest=root/f'result-{side}-{rep}-{role}.json'
                    subprocess.run([sys.executable,Path(__file__),'--worker',root/role,root/'sdk',root/'original/live',browser/'delivery',str(side),dest],
                                   cwd=root/role,env=environment,check=True,stdout=subprocess.DEVNULL)
                    pair[role]=load(dest)
                results.append(dict(order=order,players=pair))
            cases[str(side)]=results
        measured=dict(os=platform.system(),architecture=platform.machine(),python=platform.python_version(),pairs=pairs,wire=WIRE_SHA,
                      parent=ids['parent'],candidate=ids['candidate'],profiles=profile,cases=cases)
        measured['summary']=score(measured)
        output.write_text(json.dumps(measured,separators=(',',':'),allow_nan=False)+'\n')
        print(json.dumps(measured['summary'],indent=2))
if __name__=='__main__':
    if sys.argv[1:2]==['--worker']:
        result=play(*map(Path,sys.argv[2:6]),int(sys.argv[6]))
        Path(sys.argv[7]).write_text(json.dumps(result,separators=(',',':'))+'\n')
    else:
        cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('study',type=Path);cli.add_argument('output',type=Path)
        cli.add_argument('--pairs',type=int,default=9);cli.add_argument('--official-wire',type=Path)
        a=cli.parse_args()
        benchmark(a.study.resolve(),a.output.resolve(),a.pairs,a.official_wire)
