"""Time cold first calls and replay original controls from both recorded game cameras."""
from argparse import ArgumentParser
from cProfile import Profile
from hashlib import sha256
import gc
import json
from pathlib import Path
from pstats import Stats
from statistics import median
import subprocess
import sys
from time import perf_counter_ns, thread_time_ns

HERE = Path(__file__).resolve().parent
COURSES = ('transfer', 'development')


def read(path):
    return json.loads(path.read_bytes())


def sample(source, kit, game, role, mode):
    sys.path[:0] = [str(source), str(kit)]
    from gga.protocol import Observation, tools
    from agent import Agent
    pins = read(HERE / 'players.json')
    assert sha256((source / 'agent.py').read_bytes()).hexdigest() == pins[role + '_agent']
    assert sha256((source / 'column_game.py').read_bytes()).hexdigest() == pins['column_game']
    observations = read(game / 'pictures.json')
    turns = [json.loads(t) for t in (game/'turns.jsonl').read_bytes().splitlines()]
    info = observations[0]['info']
    available = tools(info['width'], info['height'])
    keys = {key for ob in observations for _,key in ob['recent'] + [[ob['seconds'],ob['image']]]}
    pictures = {key: (game / 'pictures' / (key + '.jpg')).read_bytes() for key in keys}
    assert all(sha256(data).hexdigest() == key for key,data in pictures.items())
    player = Agent()
    gc.collect()
    first = {}
    count = 0
    for row,turn in zip(observations,turns,strict=True):
        assert row['frame'] == turn['frame'] and row['image'] == turn['image_sha256']
        packet = Observation(image=pictures[row['image']], elapsed_s=row['seconds'], frame=row['frame'],
                             frames=[(t,pictures[key]) for t,key in row['recent']], held=row['held'],
                             last_action=turn['previous'], info=info)
        profiler = Profile() if mode == 'profile' else None
        if profiler:
            profiler.enable()
        start = perf_counter_ns()
        cpu = thread_time_ns()
        action = player.step(packet, available)
        cpu = thread_time_ns() - cpu
        elapsed = perf_counter_ns() - start
        if profiler:
            profiler.disable()
        assert (action.tool,action.params) == (turn['tool'],turn['params']), (row['frame'], action, turn)
        count += 1
        if count == 1:
            first = dict(picture=row['image'], action=dict(tool=action.tool,params=action.params),
                         wall_ms=elapsed/1e6,thread_cpu_ms=cpu/1e6)
        if profiler:
            stats = Stats(profiler).stats
            first['profile'] = [dict(name=Path(f[0]).name+':'+f[2],inclusive_ms=round(1000*s[3],3))
                                for f,s in sorted(stats.items(),key=lambda item:-item[1][3])[:18]]
        if mode != 'all':
            break
    return dict(first=first,matched=count)


def compare(parent,trial,kit,originals):
    results = {}
    for course in COURSES:
        game = originals / (course + '-trial')
        def invoke(role,mode):
            source = parent if role=='parent' else trial
            cmd = [sys.executable, __file__, 'sample',source,kit,game,role,mode]
            return json.loads(subprocess.check_output(cmd))
        runs = {'parent': [], 'trial': []}
        for index in range(12):
            order = ('parent','trial') if index%2==0 else ('trial','parent')
            for role in order:
                runs[role].append(invoke(role,'first')['first'])
        full = {role:invoke(role,'all')['matched'] for role in runs}
        assert set(full.values())=={149}
        profiles = {role:invoke(role,'profile')['first'] for role in runs}
        summary = {role:{key:median(r[key] for r in samples) for key in ('wall_ms','thread_cpu_ms')}
                   for role,samples in runs.items()}
        gain = 1-summary['trial']['wall_ms']/summary['parent']['wall_ms']
        results[course] = dict(runs=runs,matched=full,profile=profiles,median=summary,wall_reduction=gain)
    return results


if __name__ == '__main__':
    p = ArgumentParser(description=__doc__)
    subs = p.add_subparsers(dest='command',required=True)
    s = subs.add_parser('sample')
    for name in ('source','kit','game'):
        s.add_argument(name,type=Path)
    s.add_argument('role',choices=('parent','trial'))
    s.add_argument('mode',choices=('all','first','profile'))
    c = subs.add_parser('compare')
    for name in ('parent','trial','kit','originals','out'):
        c.add_argument(name,type=Path)
    a = p.parse_args()
    if a.command == 'sample':
        print(json.dumps(sample(a.source,a.kit,a.game,a.role,a.mode)))
    else:
        result=compare(a.parent,a.trial,a.kit,a.originals)
        a.out.write_text(json.dumps(result,indent=2)+'\n')
        print({k:v['median'] for k,v in result.items()})
