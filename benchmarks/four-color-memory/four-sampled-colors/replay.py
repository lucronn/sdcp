"""Compare complete notebook callbacks using fresh copies of original organizer packets."""
from argparse import ArgumentParser
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
from time import thread_time_ns
from unittest.mock import patch

HERE = Path(__file__).resolve().parent


def load(path):
    return json.loads(path.read_bytes())


def one(source, kit, episode, role, trace, builds=HERE / "builds.json"):
    pins = load(builds)[role]
    for module in ("agent", "flash_sequence"):
        assert sha256((source / (module + ".py")).read_bytes()).hexdigest() == pins[module]
    sys.path[:0] = [str(source), str(kit)]
    from agent import Agent
    import flash_sequence as flash
    import jpeg_rows
    from gga.protocol import Observation

    packets = load(episode / "pictures.json")
    turns = [json.loads(line) for line in (episode / "turns.jsonl").read_bytes().splitlines()]
    metadata = load(episode / "practice.json")
    photos = {p.stem: p.read_bytes() for p in (episode / "pictures").glob("*.jpg")}
    assert all(sha256(jpeg).hexdigest() == key for key, jpeg in photos.items())
    final = round(metadata["game_s"] * 20) - 4
    assert [p["frame"] for p in packets] == list(range(4, final + 1, 4))
    assert [round(t*20) for p in packets for t, _ in p["recent"]] == list(range(1, final+1))
    player = Agent()
    costs = []
    readings = []
    rows = []
    with ExitStack() as stack:
        if trace:
            original_sample = flash.AddedLightSequence.sample
            def sample(reader, jpeg):
                values = original_sample(reader, jpeg)
                readings.append((reader.last_frame, reader.phase, reader.pads, values))
                return values

            full = stack.enter_context(patch.object(flash, "thumbnail", wraps=flash.thumbnail))
            original_bands = jpeg_rows.read_bands
            def bands(jpeg, width, height, reduction, intervals):
                result = original_bands(jpeg, width, height, reduction, intervals)
                if result is not None:
                    rows.append((sum(end-start for start,end in intervals), (height+reduction-1)//reduction))
                return result
            stack.enter_context(patch.object(flash.AddedLightSequence, "sample", sample))
            stack.enter_context(patch.object(jpeg_rows, "read_bands", bands))
        info = packets[0]["info"]
        for packet, expected in zip(packets, turns, strict=True):
            assert packet["frame"] == expected["frame"] and not packet.get("history")
            if packet["info"] is not None:
                info = packet["info"]
            now = packet["seconds"]
            frames = [(t, memoryview(photos[k]).tobytes()) for t,k in packet["recent"]]
            obs = Observation(frame=packet["frame"], elapsed_s=now, frames=frames,
                              image=memoryview(photos[packet["image"]]).tobytes(),
                              info={**info, "remaining_s":metadata["game_s"]-now},
                              held=packet["held"], last_action=expected["previous"])
            start = thread_time_ns()
            action = player.step(obs, None)
            costs.append(thread_time_ns()-start)
            assert (action.tool, action.params) == (expected["tool"], expected["params"]), packet["frame"]
        if trace:
            assert readings and full.call_count
            return dict(sample_count=len(readings), sample_trace=sha256(json.dumps(readings).encode()).hexdigest(),
                        thumbnail_calls=full.call_count, band_sizes=sorted(set(rows)),
                        band_reads=len(rows), decoded_band_rows=sum(s for s,_ in rows),
                        corresponding_full_rows=sum(h for _,h in rows), frames=final, decisions=len(turns))
    return dict(total_cpu_ms=sum(costs)/1e6, per_turn_ns=costs)


def compare(previous, trial, kit, episode, count=7, *, builds=HERE / "builds.json"):
    def run(role, trace=False):
        source = previous if role == "previous" else trial
        cmd = [sys.executable, __file__, "--one", source, kit, episode, "--role", role, "--builds", builds]
        if trace:
            cmd.append("--trace")
        return json.loads(subprocess.check_output(cmd))
    roles = ("previous", "trial")
    traces = {role:run(role, True) for role in roles}
    assert traces["previous"]["sample_trace"] == traces["trial"]["sample_trace"]
    assert traces["trial"]["band_reads"] > 0
    runs = {role:[] for role in roles}
    for i in range(count):
        for role in roles[::1 if i%2==0 else -1]:
            runs[role].append(run(role))
    totals = {role:median([r["total_cpu_ms"] for r in runs[role]]) for role in roles}
    return dict(system=platform.system(), machine=platform.machine(), python=platform.python_version(),
                trace=traces, runs=runs, median_callback_total_ms=totals,
                percent_less=100*(1-totals["trial"]/totals["previous"]))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--one", type=Path, nargs=3)
    cli.add_argument("--role", choices=("previous","trial"))
    cli.add_argument("--trace", action="store_true")
    cli.add_argument("--compare", type=Path, nargs=4)
    cli.add_argument("--output", type=Path)
    cli.add_argument("--builds", type=Path, default=HERE / "builds.json")
    args = cli.parse_args()
    if args.one:
        print(json.dumps(one(*args.one, args.role, args.trace, args.builds)))
    else:
        result = compare(*args.compare, builds=args.builds)
        args.output.write_text(json.dumps(result, separators=(",",":"))+"\n")
        print(result["median_callback_total_ms"],result["percent_less"],flush=True)
