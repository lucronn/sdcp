"""Replay ordinary organizer inputs, compare all moves and time only player decisions."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from statistics import median
from time import process_time_ns
from types import SimpleNamespace
import gzip
import json
import platform
import subprocess
import sys
import tarfile


def stream(camera):
    with tarfile.open(fileobj=BytesIO(gzip.decompress(camera.read_bytes())), mode="r:") as archive:
        packets = json.load(archive.extractfile("pictures.json"))
        turns = [json.loads(line) for line in archive.extractfile("turns.jsonl")]
        images = {}
        info = None
        for packet, turn in zip(packets, turns, strict=True):
            assert packet["frame"] == turn["frame"] and packet["image"] == turn["image_sha256"]
            key = packet["image"]
            if key not in images:
                jpeg = archive.extractfile("pictures/" + key + ".jpg").read()
                assert sha256(jpeg).hexdigest() == key
                images[key] = jpeg
            info = packet["info"] or info
            yield (SimpleNamespace(frame=packet["frame"], image=images[key], info=info,
                                   last_action=turn["previous"]), [turn["tool"], turn["params"]])


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), default=int).encode()).hexdigest()


def sample(source, camera):
    observations = list(stream(camera))
    sys.path.insert(0, str(source.resolve()))
    before_import = process_time_ns()
    import agent
    from minefield import Minefield
    before_init = process_time_ns()
    player = Minefield()
    cpu_ns = process_time_ns() - before_init
    controls, readings = [], []
    for obs, expected in observations:
        start = process_time_ns()
        picked = list(player.decide(obs, agent.slide_number))
        cpu_ns += process_time_ns() - start
        assert picked == expected, (obs.frame, picked, expected)
        controls.append([obs.frame, picked])
        readings.append([obs.frame, player.board, player.balance, player.help, player.button,
                         None if player.flags is None else sorted(player.flags)])
    return {"turns": len(controls), "moves": digest(controls), "board_and_footer": digest(readings),
            "decision_ms": cpu_ns / 1e6, "import_ms": (before_init-before_import)/1e6}


def compare(original, candidate, camera, pairs):
    samples = {"original": [], "candidate": []}
    sources = {"original": original, "candidate": candidate}
    order = []
    for pair in range(pairs):
        roles = ("original", "candidate") if pair % 2 == 0 else ("candidate", "original")
        for role in roles:
            run = json.loads(subprocess.check_output([sys.executable, __file__, "--single", sources[role], camera]))
            samples[role].append(run)
            order.append(role)
    for key in ("turns", "moves", "board_and_footer"):
        assert len({run[key] for runs in samples.values() for run in runs}) == 1, key
    medians = {role: median(sample["decision_ms"] for sample in runs) for role, runs in samples.items()}
    return {"host": platform.platform(), "python": platform.python_version(), "order": order,
            "camera_sha256": sha256(camera.read_bytes()).hexdigest(), "matched_turns": run["turns"],
            "median_decision_ms": medians, "cpu_reduction_pct": 100*(1-medians["candidate"]/medians["original"]),
            "samples": samples}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--single", type=Path)
    cli.add_argument("--original", type=Path)
    cli.add_argument("--candidate", type=Path)
    cli.add_argument("--pairs", type=int, default=7)
    cli.add_argument("camera", type=Path)
    args = cli.parse_args()
    if args.single:
        output = sample(args.single, args.camera)
    else:
        if not args.original or not args.candidate or args.pairs <= 0:
            cli.error("provide both source directories and a positive number of pairs")
        output = compare(args.original, args.candidate, args.camera, args.pairs)
    print(json.dumps(output, indent=2))
