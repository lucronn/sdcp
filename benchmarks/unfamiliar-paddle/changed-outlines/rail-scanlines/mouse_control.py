"""Cross the Python sources and change-grid libraries on the pointer-only control recording."""
from argparse import ArgumentParser
from contextlib import ExitStack
from ctypes import CDLL
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from statistics import median
import subprocess
import sys
from time import thread_time_ns
from unittest.mock import patch

from build import BENCHMARKS, HERE, build
from hosted_scanlines import compile_helpers
from measure_players import packets, play, source_path


def one(source, library, kit, archive):
    source_path(source,kit)
    import change_scan
    import agent
    import paddle
    observations, catalog = packets(archive)
    totals = {}
    def wrap(owner,name):
        original = getattr(owner,name)
        def clock(*args,**kwargs):
            start=thread_time_ns()
            result=original(*args,**kwargs)
            totals[name]=totals.get(name,0)+thread_time_ns()-start
            return result
        return patch.object(owner,name,clock)

    with ExitStack() as stack:
        stack.enter_context(patch.object(change_scan,'_rgb_libraries',lambda: iter((CDLL(str(library)),))))
        # The original three-camera comparison reaches the mouse game in a warm interpreter.
        controls,_ = play(observations,catalog)
        _, ns = play(observations,catalog)
        for owner,name in ((agent,'game_thumbnail'),(change_scan.ContrastOutline,'read'),(agent,'component_boxes')):
            stack.enter_context(wrap(owner,name))
        profiled, ns_profiled=play(observations,catalog)
        assert profiled==controls
    return dict(total_ms=sum(ns)/1e6,profiled_ms=sum(ns_profiled)/1e6,
                stages_ms={k:v/1e6 for k,v in totals.items()},
                actions=sha256(json.dumps(controls).encode()).hexdigest())


def hosted(root):
    root.mkdir()
    pins=json.loads((HERE/'builds.json').read_bytes())
    prepare=run_path(str(BENCHMARKS/'submission-output/public-roster/hosted-linux/prepare.py'))
    prev=root/'previous'
    prepare['stage'](prev, notebook_release=pins['previous'], keep_source_archive=True)
    compile_helpers(prev/'sdcp-contest.ipynb', prev/'source')
    trial=root/'trial'
    kit=prev/'kit'
    build(prev/'practice-source.tar.gz',kit,trial)
    paths={'previous':prev/'source','trial':trial/'installed'}
    archive=HERE.parents[1]/'pointer/acknowledged/mac/trial-mouse.tar.xz'
    combos=[(p,l) for p in paths for l in paths]
    recorded={f'{p}-{l}':[] for p,l in combos}
    for i in range(5):
        for p,l in combos[i%4:]+combos[:i%4]:
            cmd=[sys.executable,Path(__file__).resolve(),'--one',paths[p],paths[l]/'change_grid_v1.so',kit,archive]
            recorded[f'{p}-{l}'].append(json.loads(subprocess.check_output(cmd)))
    assert len({row['actions'] for rounds in recorded.values() for row in rounds})==1
    medians={pair:median(row['total_ms'] for row in rounds) for pair,rounds in recorded.items()}
    dest=root/'evidence'
    dest.mkdir()
    (dest/'mouse-control.json').write_text(json.dumps(dict(samples=recorded,medians_ms=medians),indent=2)+'\n')
    print(medians)


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--one',nargs=4,type=Path)
    parser.add_argument('root',type=Path,nargs='?')
    args=parser.parse_args()
    if args.one:
        print(json.dumps(one(*args.one)))
    elif args.root:
        hosted(args.root.resolve())
    else:
        parser.error('Supply a working directory')
