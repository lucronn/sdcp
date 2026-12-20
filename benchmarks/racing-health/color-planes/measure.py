"""Run the original stock packets through two frozen, warmed organizer notebooks."""
import argparse
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess
import sys
from time import perf_counter_ns, process_time_ns
from types import SimpleNamespace


def load_packets(game):
    directory = game / "pictures"
    if not directory.is_dir():
        directory = game.parent / "pictures"

    @lru_cache(maxsize=None)
    def jpeg(key):
        data = (directory / (key + ".jpg")).read_bytes()
        assert sha256(data).hexdigest() == key
        return data

    observations = []
    rows = (game / "packets.jsonl").read_bytes().splitlines()
    turns = (game / "turns.jsonl").read_bytes().splitlines()
    for raw, turn in zip(rows, turns, strict=True):
        p, t = json.loads(raw), json.loads(turn)
        if "info" in p:
            info = p["info"]
        assert p["frame"] == t["frame"] and p["image"] == t["image_sha256"]
        obs = SimpleNamespace(**(p | dict(info=info, image=jpeg(p["image"]),
                                          frames=[(f, jpeg(k)) for f, k in p["frames"]])))
        observations.append((obs, t["tool"], t["params"]))
    return observations


def worker(game, runtime, sdk, role, inspect):
    import struct
    sys.path[:0] = [str(runtime), str(sdk)]
    import agent

    assert Path(agent.__file__).resolve().parent == runtime
    assert agent.change_scan.label_reader() is not None
    if role == "candidate":
        assert agent.change_scan.plane_reader() is not None
    observations = load_packets(game)
    masks = sha256()
    boards = 0
    if inspect:
        for obs, _, _ in observations:
            board = agent.track_image(obs.image)
            assert board is not None
            colors = agent.race_colors(board)
            assert len(colors) == 7
            masks.update(struct.pack(">III", obs.frame, *board.size))
            for mask in colors:
                assert mask.mode == "L" and mask.size == board.size
                masks.update(mask.tobytes())
            boards += 1
    # Prime software, imports and the complete image path. The timed player
    # starts with a fresh driver and receives each packet once, in game order.
    for timing in (False, True):
        driver = agent.Agent()
        samples = []
        for obs, tool, params in observations:
            if timing:
                start = process_time_ns()
                wall = perf_counter_ns()
            action = driver.step(obs, [])
            if timing:
                elapsed = perf_counter_ns() - wall
                samples.append([obs.frame, process_time_ns() - start, elapsed])
            assert (action.tool, action.params) == (tool, params), obs.frame
    return dict(samples=samples, boards=boards, masks=masks.hexdigest() if inspect else None)


def measure(game, installed, candidate, sdk):
    results = []
    for repeat in range(5):
        roles = ["installed", "candidate"] if repeat % 2 == 0 else ["candidate", "installed"]
        for role in roles:
            runtime = installed if role == "installed" else candidate
            command = [sys.executable, __file__, "worker", str(game), str(runtime), str(sdk), role]
            if not repeat:
                command.append("--inspect")
            result = json.loads(subprocess.check_output(command))
            results.append(result | dict(role=role, repeat=repeat))
    assert results[0]["masks"] == results[1]["masks"] and results[0]["boards"] == results[1]["boards"] > 0
    sources = {name: {f: sha256((runtime / f).read_bytes()).hexdigest() for f in ("agent.py", "change_scan.py")}
               for name, runtime in [("installed", installed), ("candidate", candidate)]}
    return dict(host=platform.system(), architecture=platform.machine(), runs=results, sources=sources,
                packets_sha256=sha256((game / "packets.jsonl").read_bytes()).hexdigest(),
                turns_sha256=sha256((game / "turns.jsonl").read_bytes()).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="operation", required=True)
    one = subs.add_parser("worker")
    all_runs = subs.add_parser("measure")
    for sub, names in ((one, ("game", "runtime", "sdk")), (all_runs, ("game", "installed", "candidate", "sdk"))):
        for name in names:
            sub.add_argument(name, type=lambda s: Path(s).resolve())
    one.add_argument("role", choices=("installed", "candidate"))
    one.add_argument("--inspect", action="store_true")
    args = vars(parser.parse_args())
    method = worker if args.pop("operation") == "worker" else measure
    print(json.dumps(method(**args), separators=(",", ":")))
