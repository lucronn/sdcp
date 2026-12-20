"""Time the two frozen notebook callbacks on the same 128 recorded requests."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from time import perf_counter_ns, thread_time_ns


def replay(role, runtime, official, capture, identity):
    expected = identity["candidate_sources" if role == "candidate" else "previous_sources"]
    for name in ("agent.py", "jpeg_rows.py"):
        assert sha256((runtime / name).read_bytes()).hexdigest() == expected[name]
    sys.path[:0] = [str(runtime.resolve()), str(official.resolve())]
    import agent
    from gga import protocol
    from kaggle_evaluation.gga.gga_inference_server import _reconstruct_observation

    rows = list(map(json.loads, (capture / "turns.jsonl").read_bytes().splitlines()))
    assert [row["frame"] for row in rows] == list(range(4, 513, 4))
    game = json.loads((official / "games.json").read_bytes())["games"]["blarglike"]
    tools = protocol.tools(1600, 1000)
    requests = []
    for row in rows:
        digest = row["image_sha256"]
        data = (capture / "pictures" / (digest + ".jpg")).read_bytes()
        assert sha256(data).hexdigest() == digest
        info = dict(game, fps=row["fps"], grid_frames=row["grid_frames"],
                    width=1600, height=1000, remaining_s=30-row["seconds"])
        requests.append(_reconstruct_observation(dict(image=data, frame=row["frame"],
                        elapsed_s=row["seconds"], last_action=row["previous"], info=info)))

    player = agent.Agent()
    cpu_ns, wall_ns, actions = [], [], []
    for row, request in zip(rows, requests, strict=True):
        wall = perf_counter_ns()
        cpu = thread_time_ns()
        action = player.step(request, tools)
        cpu_ns.append(thread_time_ns()-cpu)
        wall_ns.append(perf_counter_ns()-wall)
        assert [action.tool, action.params] == [row["tool"], row["params"]], row["frame"]
        actions.append([row["frame"], row["image_sha256"], action.tool, action.params])
    return dict(actions_sha256=sha256(json.dumps(actions, sort_keys=True).encode()).hexdigest(),
                cpu_ns=cpu_ns, wall_ns=wall_ns)


def pairs(args):
    records = []
    for index in range(-1, 7):
        order = ("candidate", "parent") if index % 2 == 0 else ("parent", "candidate")
        pair = {}
        for role in order:
            command = [sys.executable, __file__, "one", role, getattr(args, role),
                       args.official, args.capture, args.identity]
            pair[role] = json.loads(subprocess.check_output(command))
        if index >= 0:
            records.append(dict(order=order, readings=pair))
    return dict(host=args.host, pairs=records)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("one")
    one.add_argument("role", choices=("parent", "candidate"))
    one.add_argument("runtime", type=Path)
    many = commands.add_parser("pairs")
    many.add_argument("host", choices=("mac", "linux"))
    many.add_argument("parent", type=Path)
    many.add_argument("candidate", type=Path)
    for command in (one, many):
        for name in ("official", "capture", "identity"):
            command.add_argument(name, type=Path)
    args = parser.parse_args()
    if args.command == "one":
        result = replay(args.role, args.runtime, args.official, args.capture,
                        json.loads(args.identity.read_bytes()))
    else:
        result = pairs(args)
    print(json.dumps(result))
