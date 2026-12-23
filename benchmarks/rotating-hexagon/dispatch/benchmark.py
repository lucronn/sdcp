"""Time two isolated notebook participants on the same original Hextris observations."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import ExitStack
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
from time import thread_time_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from records import read, save

COURSES = ('december', 'march')
ROLES = ('release', 'trial')


def observations(root, course):
    from gga.protocol import Observation, tools
    folder = root / 'mac' / course / 'steering'
    packets = read(folder / 'pictures.json')
    turns = [json.loads(line) for line in (folder / 'turns.jsonl').read_bytes().splitlines()]
    info = packets[0]['info']
    assert len(turns) == len(packets) == 149
    @lru_cache(maxsize=600)
    def jpeg(key):
        raw = (root / 'pictures' / (key+'.jpg')).read_bytes()
        assert sha256(raw).hexdigest() == key
        return raw
    sequence = []
    for packet, turn in zip(packets, turns, strict=True):
        pictures = [(s, jpeg(k)) for s, k in packet['recent']]
        assert packet['image'] == turn['image_sha256'] and pictures[-1][1] == jpeg(packet['image'])
        obs = Observation(image=pictures[-1][1], elapsed_s=packet['seconds'], frame=packet['frame'],
                          info={**info,'remaining_s':round(30-packet['seconds'],5)},
                          held=packet['held'], frames=pictures, last_action=turn['previous'])
        sequence.append((obs,(turn['tool'],turn['params'])))
    return tools(info['width'], info['height']), sequence


def worker(recordings, source, kit, role):
    sys.path[:0] = [str(source), str(kit)]
    from agent import Agent
    assert sha256((source/'agent.py').read_bytes()).hexdigest() == read(HERE/'builds.json')[role]['agent']
    data = {course: observations(recordings, course) for course in COURSES}
    print('ready', flush=True)
    for line in sys.stdin:
        course, counted = json.loads(line)
        catalog, sequence = data[course]
        agent = Agent()
        counts = Counter()
        if counted:
            original = agent.prepare_flight_frame
            def flight(obs):
                counts['flight'] += 1
                return original(obs)
            agent.prepare_flight_frame = flight
        timings, different = [], []
        for obs, expected in sequence:
            start = thread_time_ns()
            action = agent.step(obs, catalog)
            timings.append(thread_time_ns()-start)
            if (action.tool,action.params) != expected:
                different.append(obs.frame)
        result = dict(total_ns=sum(timings), first_ns=timings[0], different=different, decisions=len(sequence))
        if counted:
            result['flight_scans'] = counts['flight']
        print(json.dumps(result), flush=True)


def measure(recordings, release, trial, kit):
    data = {}
    with ExitStack() as stack:
        workers = {}
        for role,source in zip(ROLES,(release,trial),strict=True):
            process = stack.enter_context(subprocess.Popen(
                [sys.executable, __file__, 'worker', recordings, source, kit, role],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1))
            stack.callback(process.stdin.close)
            assert process.stdout.readline().strip() == 'ready'
            workers[role] = process
        def call(role, course, counted):
            proc = workers[role]
            proc.stdin.write(json.dumps([course,counted])+'\n')
            proc.stdin.flush()
            return json.loads(proc.stdout.readline())
        for course in COURSES:
            audits = {r: call(r, course, True) for r in ROLES}
            passes = []
            for index in range(8):
                order = ROLES if index%2 == 0 else ROLES[::-1]
                passes.append({r:call(r,course,False) for r in order})
            rows = {}
            for role in ROLES:
                samples = [p[role] for p in passes]
                assert all(row['decisions']==149 for row in [audits[role],*samples])
                rows[role] = dict(episode_ms=round(median(row['total_ns'] for row in samples)/1e6,3),
                                  first_ms=round(median(row['first_ns'] for row in samples)/1e6,3))
            gain = 100*(1-rows['trial']['episode_ms']/rows['release']['episode_ms'])
            same = all(not row['different'] for series in [audits,*passes] for row in series.values())
            passed = same and audits['trial']['flight_scans']==0 and gain>=25
            data[course] = dict(audits=audits, passes=passes, medians=rows, cpu_saving_pct=round(gain,2), passed=passed)
    return dict(os=platform.system(), machine=platform.machine(), python=platform.python_version(),
                notebooks=read(HERE/'builds.json'), courses=data)


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    modes = cli.add_subparsers(dest='mode',required=True)
    w = modes.add_parser('worker')
    for key in ('recordings','source','kit'):
        w.add_argument(key,type=Path)
    w.add_argument('role',choices=ROLES)
    m = modes.add_parser('measure')
    for key in ('recordings','release','trial','kit','output'):
        m.add_argument(key,type=Path)
    args = cli.parse_args()
    if args.mode == 'worker':
        worker(args.recordings,args.source,args.kit,args.role)
    else:
        data = measure(args.recordings.resolve(),args.release.resolve(),args.trial.resolve(),args.kit.resolve())
        save(args.output,data)
        print({course:(r['medians'],r['cpu_saving_pct'],r['passed']) for course,r in data['courses'].items()})
