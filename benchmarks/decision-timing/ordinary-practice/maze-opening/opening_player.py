"""Extract and replay the actual control's first two delivered January decisions."""
from argparse import ArgumentParser
from hashlib import sha256
from itertools import islice
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns, thread_time_ns
from unittest.mock import patch

from record import MAZE, read
sys.path.insert(0, str(MAZE))
from audit_archive import copy_receipts
from pack_pair import digest, zstd_members
sys.path.insert(0, str(MAZE.parent))
from replay_controls import replay


def extract(archive, output):
    receipt = read(MAZE / "flower-then-stairs/january-archive.json")
    if digest(archive) != receipt["sha256"]:
        raise ValueError("Different dedicated Mac camera archive")
    game = "january-released"
    with TemporaryDirectory() as tmp:
        original = Path(tmp) / game
        copy_receipts(archive, Path(tmp), [game])
        with (original / "turns.jsonl").open() as source:
            rows = list(islice(source, 2))
        turns = [json.loads(row) for row in rows]
        output.mkdir(parents=True)
        (output / "turns.jsonl").write_text("".join(rows))
        (output / "practice.json").write_bytes((original / "practice.json").read_bytes())
    photos = output / "decision-pictures"
    photos.mkdir()
    wanted = {row["image_sha256"] for row in turns}
    with zstd_members(archive) as stream:
        for item in stream:
            name = Path(item.name)
            if name.parent.parts != (game, "decision-pictures") or name.stem not in wanted:
                continue
            if not item.isfile():
                raise ValueError("Expected an original control picture")
            data = stream.extractfile(item).read()
            if sha256(data).hexdigest() != name.stem:
                raise ValueError("Damaged camera")
            (photos / name.name).write_bytes(data)
            wanted.remove(name.stem)
    if wanted:
        raise ValueError("Opening pictures absent from recording")


def benchmark(source, kit, original, profile=False, *, early_readers=False):
    sys.path[:0] = [str(source), str(kit)]
    import agent
    from PIL import Image
    from cProfile import Profile
    from pstats import Stats

    receipt = read(original / "practice.json")
    identity = read(MAZE / "builds.json")["release"]
    player = read(Path(__file__).with_name("candidate.json")) if early_readers else identity
    if digest(source / "agent.py") != player["agent"] or receipt["notebook_sha256"] != identity["notebook"]:
        raise ValueError("Different participant source or notebook")
    initial = agent.Agent.step
    constructor = agent.Agent.__init__
    init_clock = {}
    calls = []

    def construct(self):
        wall, cpu = perf_counter_ns(), thread_time_ns()
        constructor(self)
        init_clock["thread_cpu_ns"] = thread_time_ns() - cpu
        init_clock["wall_ns"] = perf_counter_ns() - wall

    def measured(self, packet, tools):
        profiler = Profile() if profile else None
        plugins = "JPEG" in Image.OPEN
        if profiler:
            profiler.enable()
        wall, cpu = perf_counter_ns(), thread_time_ns()
        try:
            return initial(self, packet, tools)
        finally:
            cpu = thread_time_ns() - cpu
            wall = perf_counter_ns() - wall
            if profiler:
                profiler.disable()
            row = {"frame": packet.frame, "thread_cpu_ns": cpu, "wall_ns": wall, "jpeg_registered_on_entry": plugins}
            if profiler:
                stats = Stats(profiler).stats
                row["largest_cumulative_ms"] = [
                    {"function": Path(f[0]).name + ":" + f[2], "ms": round(1000 * values[3], 3)}
                    for f, values in sorted(stats.items(), key=lambda item: -item[1][3])[:22]]
            calls.append(row)

    with patch.object(agent.Agent, "__init__", construct), patch.object(agent.Agent, "step", measured):
        result = replay(source, kit, original)
    if result["first_change"] is not None or result["matched_before_change"] != 2:
        raise ValueError("Failed to reproduce the original two actions")
    return {"source": player["agent"], "notebook": player["notebook"], "constructor": init_clock, "calls": calls}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="command", required=True)
    get = sub.add_parser("extract")
    get.add_argument("archive", type=Path)
    get.add_argument("output", type=Path)
    run = sub.add_parser("replay")
    for name in ("source", "kit", "recording"):
        run.add_argument(name, type=Path)
    run.add_argument("--profile", action="store_true")
    run.add_argument("--early-readers", action="store_true")
    args = cli.parse_args()
    if args.command == "extract":
        extract(args.archive.resolve(), args.output.resolve())
    else:
        print(json.dumps(benchmark(args.source.resolve(), args.kit.resolve(), args.recording.resolve(),
                                   args.profile, early_readers=args.early_readers)))
