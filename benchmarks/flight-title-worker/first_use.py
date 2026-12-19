"""Time the first callback that consumes the earlier image; drain prior work between calls."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
from statistics import median
import sys
from time import perf_counter_ns, process_time_ns

from paired import HERE, contestant, finish, inputs


def prefix(seq):
    first = next(i for i, (_,_,action) in enumerate(seq)
                 if any("x" in step for step in action["params"].get("steps", [])))
    return seq[:first+1]


def run_one(cls, seq):
    agent = cls()
    queued = []
    elapsed = []
    start = process_time_ns()
    try:
        for obs, tools, expected in seq:
            previous = agent.pending_decode
            if previous is not None:
                previous.result()
            tic = perf_counter_ns()
            action = agent.step(obs, tools)
            elapsed.append(perf_counter_ns()-tic)
            if agent.pending_decode is not previous:
                queued.append(obs.frame)
            assert asdict(action)==expected
    finally:
        finish(agent)
    return dict(first_use_ms=elapsed[-1]/1e6, callback_total_ms=sum(elapsed)/1e6,
                process_cpu_ms=(process_time_ns()-start)/1e6, scheduled_frames=queued)


def report(args):
    sys.path[:0] = [str(args.parent), str(args.official)]
    identity = json.loads((HERE/"identity.json").read_bytes())
    classes = {role:contestant(getattr(args,role)/"agent.py",identity[role+"_agent"],"use_"+role)
               for role in ("parent","candidate")}
    seqs = {host:prefix(inputs(args.inputs/host/"capture")) for host in ("mac","linux")}
    rows = []
    for pair in range(8):
        order = list(classes) if pair%2==0 else list(reversed(classes))
        data = {}
        for role in order:
            data[role] = {name:run_one(classes[role], seq) for name,seq in seqs.items()}
        if pair:
            rows.append(data)
    result = {}
    for host, seq in seqs.items():
        med = {}
        for role in classes:
            trials = [r[role][host] for r in rows]
            scheduled = trials[0]["scheduled_frames"]
            assert all(t["scheduled_frames"]==scheduled for t in trials)
            med[role] = {k:round(median(t[k] for t in trials),3)
                         for k in ("first_use_ms","callback_total_ms","process_cpu_ms")}
            med[role]["scheduled_frames"] = scheduled
        result[host] = dict(first_use_frame=seq[-1][0].frame, medians=med)
    return dict(host=args.host, captures=result, raw_pairs=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("host", choices=("mac","linux"))
    for arg in ("parent","candidate","official","inputs"):
        parser.add_argument(arg,type=lambda s:Path(s).resolve())
    print(json.dumps(report(parser.parse_args()),indent=2))
