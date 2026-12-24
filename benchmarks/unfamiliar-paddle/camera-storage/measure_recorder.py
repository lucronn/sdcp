"""Replay original delivered packets through two versions of the normal recorder."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
import resource
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter
from types import ModuleType, SimpleNamespace

HERE = Path(__file__).resolve().parent
OLD = 'b4256d6d'
PLAYER = 'benchmarks/unfamiliar-paddle/play.py'


def packets(game):
    history = json.loads((game / 'pictures.json').read_bytes())
    pictures = game / 'pictures'
    info = history[0]['info']
    for row in history:
        frames = [(s, (pictures / (key + '.jpg')).read_bytes()) for s, key in row['recent']]
        image = (pictures / (row['image'] + '.jpg')).read_bytes()
        yield dict(info=info, frame=row['frame'], elapsed_s=row['seconds'], frames=frames,
                   image=image, held=row['held'])


def replay(script, game, output):
    # The participant and browser are outside this measurement. The production
    # observer receives the actual JPEG bytes, times and public fields in order.
    gateway = SimpleNamespace(_observation_request=lambda *args: None)
    def feed(args, kit):
        output.mkdir()
        for packet in packets(game):
            gateway._observation_request(None, packet, None)
    practice = ModuleType('practice_notebook')
    practice.practice = feed
    kit = ModuleType('kaggle_evaluation')
    kit.gga_gateway = SimpleNamespace(GGAGateway=gateway)
    sys.modules.update(practice_notebook=practice, kaggle_evaluation=kit)
    play = runpy.run_path(str(script))['play']
    start = perf_counter()
    play(script.parent, script.parent, script, output, 'crossing', 10, '2027-07-23')
    elapsed = perf_counter() - start
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    if sys.platform != 'darwin':
        peak *= 1024
    return dict(wall_seconds=round(elapsed, 3), peak_rss_bytes=peak)


def verify(original, copy):
    manifest = (original / 'pictures.json').read_bytes()
    assert manifest == (copy / 'pictures.json').read_bytes()
    a, b = original / 'pictures', copy / 'pictures'
    keys = {p.name for p in a.iterdir()}
    assert keys == {p.name for p in b.iterdir()}
    total = 0
    for name in keys:
        data = (b / name).read_bytes()
        assert sha256(data).hexdigest() + '.jpg' == name and (a / name).read_bytes() == data
        total += len(data)
    return dict(manifest_sha256=sha256(manifest).hexdigest(), pictures=len(keys),
                unique_jpeg_bytes=total, packets=len(json.loads(manifest)))


def bench(game, destination):
    repo = HERE.parents[2]
    rows = []
    with TemporaryDirectory(dir=destination.parent) as temp:
        work = Path(temp)
        earlier = work / 'earlier.py'
        earlier.write_bytes(subprocess.check_output(['git','show',OLD+':'+PLAYER], cwd=repo))
        # Two cold process launches per recorder, in counterbalanced order.
        for role, script in [('release',earlier), ('bounded',repo/PLAYER),
                             ('bounded',repo/PLAYER), ('release',earlier)]:
            with TemporaryDirectory(dir=work) as run:
                output = Path(run) / 'capture'
                response = subprocess.check_output([sys.executable,__file__,str(game),'--worker',
                                                    str(script),str(output)], text=True)
                row = dict(recorder=role, **json.loads(response))
                row.update(verify(game, output))
                rows.append(row)
    result = dict(platform=platform.platform(), python=platform.python_version(),
                  baseline_commit=OLD, runs=rows)
    destination.write_text(json.dumps(result, indent=2)+'\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('game', type=Path)
    parser.add_argument('--worker', nargs=2, type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.worker:
        script, output = args.worker
        print(json.dumps(replay(script, args.game, output)))
    elif args.output:
        bench(args.game.resolve(), args.output.resolve())
    else:
        parser.error('specify --output')
