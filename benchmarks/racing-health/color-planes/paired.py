"""Follow-up diagnostic. Alternate the first player on every frame on one guest vCPU."""
import argparse
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
from time import process_time_ns

from measure import load_packets


def serve(game, runtime, sdk, core):
    if core >= 0:
        os.sched_setaffinity(0, {core})
    sys.path[:0] = [str(runtime), str(sdk)]
    import agent

    sequence = load_packets(game)
    driver = agent.Agent()
    for obs, tool, params in sequence:
        action = driver.step(obs, [])
        assert (action.tool, action.params) == (tool, params)
    classify = agent.race_colors
    color_ns = 0

    def measured(board):
        nonlocal color_ns
        before = process_time_ns()
        colors = classify(board)
        color_ns += process_time_ns() - before
        return colors

    agent.race_colors = measured
    print(len(sequence), flush=True)
    for line in sys.stdin:
        i = int(line)
        if i == 0:
            driver = agent.Agent()
        obs, tool, params = sequence[i]
        faults = resource.getrusage(resource.RUSAGE_SELF).ru_minflt
        color_ns = 0
        before = process_time_ns()
        action = driver.step(obs, [])
        elapsed = process_time_ns() - before
        faults = resource.getrusage(resource.RUSAGE_SELF).ru_minflt - faults
        assert (action.tool, action.params) == (tool, params)
        print(obs.frame, elapsed, color_ns, faults, flush=True)


def compare(game, installed, candidate, sdk):
    core = min(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else -1
    workers = []
    try:
        for path in (installed, candidate):
            worker = subprocess.Popen([sys.executable, __file__, "serve", game, path, sdk, str(core)],
                                      stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
            workers.append(worker)
        a, b = [int(w.stdout.readline()) for w in workers]
        assert a == b and a > 400
        rows = []
        for repeat in range(5):
            for index in range(a):
                first = (repeat + index) % 2
                sample = [None, None]
                for who in (first, 1 - first):
                    worker = workers[who]
                    print(index, file=worker.stdin, flush=True)
                    sample[who] = list(map(int, worker.stdout.readline().split()))
                    assert len(sample[who]) == 4
                assert sample[0][0] == sample[1][0]
                rows.append([repeat, first, sample[0][0], sample[0][1:], sample[1][1:]])
        for worker in workers:
            worker.stdin.close()
            assert worker.wait(timeout=10) == 0
        return dict(core=core, turns=a, repeats=5, samples=rows)
    finally:
        for worker in workers:
            if worker.poll() is None:
                worker.terminate()
                worker.wait()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    worker = subs.add_parser("serve")
    front = subs.add_parser("compare")
    for p, fields in ((worker, ("game", "runtime", "sdk")), (front, ("game","installed","candidate","sdk"))):
        for field in fields:
            p.add_argument(field, type=lambda s: Path(s).resolve())
    worker.add_argument("core", type=int)
    args = vars(parser.parse_args())
    if args.pop("command") == "serve":
        serve(**args)
    else:
        print(json.dumps(compare(**args), separators=(",", ":")))
