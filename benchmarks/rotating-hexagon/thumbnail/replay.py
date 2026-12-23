"""Compare complete participant steps and every archived board image."""
import argparse
from contextlib import ExitStack
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
from time import thread_time_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'dispatch'))
from benchmark import COURSES, ROLES, observations, read, save


def worker(recordings, source, kit, role):
    sys.path[:0] = [str(source), str(kit)]
    from agent import Agent
    assert sha256((source / 'agent.py').read_bytes()).hexdigest() == read(HERE / 'builds.json')[role]['agent']
    boards = {name: observations(recordings, name) for name in COURSES}
    print('ready', flush=True)
    for command in sys.stdin:
        catalog, sequence = boards[command.strip()]
        actor = Agent()
        times = []
        for obs, expected in sequence:
            start = thread_time_ns()
            action = actor.step(obs, catalog)
            times.append(thread_time_ns() - start)
            assert (action.tool, action.params) == expected, (role, obs.frame)
        print(json.dumps(dict(total_ns=sum(times), first_ns=times[0], matching=len(times))), flush=True)


def measure(recordings, release, trial, kit):
    pinned = None
    if hasattr(os, 'sched_setaffinity'):
        pinned = min(os.sched_getaffinity(0))
        os.sched_setaffinity(0, {pinned})
    result = {}
    with ExitStack() as stack:
        workers = {}
        for role, source in zip(ROLES, (release, trial), strict=True):
            proc = stack.enter_context(subprocess.Popen(
                [sys.executable, __file__, 'worker', recordings, source, kit, role],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1))
            stack.callback(proc.stdin.close)
            assert proc.stdout.readline().strip() == 'ready'
            workers[role] = proc

        def run(role, board):
            proc = workers[role]
            proc.stdin.write(board + '\n')
            proc.stdin.flush()
            return json.loads(proc.stdout.readline())

        for board in COURSES:
            warm = {role: run(role, board) for role in ROLES}
            pairs = [{role: run(role, board) for role in (ROLES if i % 2 == 0 else ROLES[::-1])}
                     for i in range(8)]
            ms = {role: median(pair[role]['total_ns'] for pair in pairs) / 1e6 for role in ROLES}
            gain = 100 * (1 - ms['trial'] / ms['release'])
            result[board] = dict(warm=warm, passes=pairs, median_episode_ms=ms,
                                 cpu_saving_pct=round(gain, 2), passed=gain >= 25)
    return dict(os=platform.system(), machine=platform.machine(), python=platform.python_version(),
                pinned_logical_cpu=pinned, notebooks=read(HERE / 'builds.json'), courses=result)


def pixels(recordings, release, trial, kit):
    sys.path[:0] = [str(trial), str(kit)]
    import agent
    from jpeg_rows import PuzzleThumbnail
    spec = importlib.util.spec_from_file_location('released_player', release / 'agent.py')
    reference = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = reference
    spec.loader.exec_module(reference)
    ids = read(HERE / 'builds.json')
    for role, source in zip(ROLES, (release, trial), strict=True):
        assert sha256((source / 'agent.py').read_bytes()).hexdigest() == ids[role]['agent']

    def compare(stream):
        reader = PuzzleThumbnail.create()
        assert reader is not None
        combined = sha256()
        count = 0
        for key, data in stream:
            assert sha256(data).hexdigest() == key
            before = reader.previous
            rgb = agent.game_thumbnail(data, 256, reader).tobytes()
            assert reader.previous is not None and reader.previous is not before, key
            assert rgb == reference.game_thumbnail(data, 256).tobytes(), key
            combined.update(bytes.fromhex(key))
            combined.update(sha256(rgb).digest())
            count += 1
        return dict(accepted_and_matched=count, ordered_digest=combined.hexdigest())

    output = {}
    for course in COURSES:
        _, sequence = observations(recordings, course)
        output[course] = compare((sha256(obs.image).hexdigest(), obs.image) for obs, _ in sequence)
    output['all_unique'] = compare((p.stem, p.read_bytes()) for p in sorted((recordings / 'pictures').glob('*.jpg')))
    assert output['all_unique']['accepted_and_matched'] == 4417
    return output


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest='mode', required=True)
    child = modes.add_parser('worker')
    for name in ('recordings', 'source', 'kit'):
        child.add_argument(name, type=Path)
    child.add_argument('role', choices=ROLES)
    for name in ('measure', 'pixels'):
        cmd = modes.add_parser(name)
        for arg in ('recordings', 'release', 'trial', 'kit', 'output'):
            cmd.add_argument(arg, type=Path)
    a = parser.parse_args()
    if a.mode == 'worker':
        worker(a.recordings, a.source, a.kit, a.role)
    else:
        function = measure if a.mode == 'measure' else pixels
        data = function(*(p.resolve() for p in (a.recordings, a.release, a.trial, a.kit)))
        save(a.output, data)
        print({k: v['cpu_saving_pct'] for k, v in data['courses'].items()} if a.mode == 'measure' else data)
