"""Exercise the frozen callbacks on the original multi-JPEG observations and actual expected actions."""
import argparse
from dataclasses import asdict, replace
import json
from pathlib import Path
from statistics import median
import sys
from time import perf_counter_ns, process_time_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "flight-decode-wait"))
from replay import contestant, digest, inputs


def finish(agent):
    if agent.frame_decoder is not None:
        agent.frame_decoder.shutdown()


def check_episode(agent_class, sequence):
    agent = agent_class()
    returned, modes = [], []
    try:
        for obs, tools, expected in sequence:
            first = agent.frame_decoder is None
            action = asdict(agent.step(obs, tools))
            assert action == expected, (obs.frame, action, expected)
            if len(modes) < 2 or first and agent.frame_decoder is not None:
                modes.append(dict(frame=obs.frame, tool=action["tool"], worker=agent.frame_decoder is not None))
            returned.append(action)
    finally:
        finish(agent)
    return dict(turns=len(returned), digest=digest(returned), opening_and_worker_start=modes)


def uncertain_history(parent, candidate, sequence):
    obs, tools, _ = next((o,t,e) for o,t,e in sequence
                         if any("x" in step for step in e["params"].get("steps", [])))
    results = []
    for cls in (parent, candidate):
        agent = cls()
        try:
            results.append(asdict(agent.step(replace(obs, frames=[]), tools)))
            assert agent.frame_decoder is None
        finally:
            finish(agent)
    assert results[0] == results[1]
    return obs.frame


def sample(cls, sequence, count):
    agent = cls()
    reply = []
    steps = sequence[:count]
    cpu = process_time_ns()
    started = perf_counter_ns()
    try:
        for obs, tools, expected in steps:
            reply.append(agent.step(obs, tools))
        elapsed = perf_counter_ns() - started
    finally:
        finish(agent)
    used = process_time_ns() - cpu
    assert [asdict(action) for action in reply] == [expected for _, _, expected in steps]
    return dict(cpu_ns=used, elapsed_ns=elapsed)


def run(args):
    ids = json.loads((HERE/"identity.json").read_bytes())
    sys.path[:0] = [str(args.parent), str(args.official)]
    parent = contestant(args.parent/"agent.py", ids["parent_agent"], "title_original")
    candidate = contestant(args.candidate/"agent.py", ids["candidate_agent"], "title_trial")
    for path in args.parent.glob("*.py"):
        if path.name != "agent.py":
            assert path.read_bytes() == (args.candidate/path.name).read_bytes()
    runs = {host:inputs(args.inputs/host/"capture") for host in ("mac", "linux")}
    checks = {}
    for host, seq in runs.items():
        old, new = check_episode(parent, seq), check_episode(candidate, seq)
        assert old["digest"] == new["digest"] and new["turns"] == (149 if host == "mac" else 146)
        assert all(r["worker"] and r["tool"]=="click" for r in old["opening_and_worker_start"][:2])
        assert all(not r["worker"] and r["tool"]=="click" for r in new["opening_and_worker_start"][:2])
        assert new["opening_and_worker_start"][-1]["worker"]
        checks[host] = dict(parent=old, candidate=new,
                            no_earlier_image_case_frame=uncertain_history(parent,candidate,seq))
    groups = []
    for pair in range(8):
        order = [("parent", parent), ("candidate", candidate)]
        if pair % 2:
            order.reverse()
        timings = {}
        for name, cls in order:
            timings[name] = {host:{str(n):sample(cls, seq, n) for n in (2,10)} for host,seq in runs.items()}
        if pair:
            def total(role,n,clock):
                return sum(timings[role][host][str(n)][clock] for host in runs)
            groups.append(dict(order=[s for s,_ in order], timings=timings,
                               title_cpu_ratio=total("candidate",2,"cpu_ns")/total("parent",2,"cpu_ns"),
                               first_ten_wall_ratio=total("candidate",10,"elapsed_ns")/total("parent",10,"elapsed_ns")))
    cpu = median(r["title_cpu_ratio"] for r in groups)
    wall = median(r["first_ten_wall_ratio"] for r in groups)
    return dict(host=args.host, checks=checks, pairs=groups, title_cpu_change_percent=round(100*(cpu-1),2),
                first_ten_wall_change_percent=round(100*(wall-1),2), passed_timing=cpu<=.85 and wall<=1.05)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("host", choices=("mac","linux"))
    for arg in ("parent","candidate","official","inputs"):
        parser.add_argument(arg, type=lambda s: Path(s).resolve())
    print(json.dumps(run(parser.parse_args()),indent=2))
