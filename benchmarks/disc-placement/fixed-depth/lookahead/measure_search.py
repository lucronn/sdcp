"""Compare planning time and completed depth on the same photographed positions."""
from argparse import ArgumentParser
import ctypes
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from assess import moves, read


def planner(source, role):
    with TemporaryDirectory() as tmp:
        notebook = Path(tmp) / "check.ipynb"
        subprocess.run([sys.executable, source / "build_submission.py", notebook], check=True)
        if sha256(notebook.read_bytes()).hexdigest() != read(HERE / "builds.json")[role]["notebook"]:
            raise ValueError("The source rebuilt a different notebook")
    spec = importlib.util.spec_from_file_location("disc_" + role, source / "disc_board.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def measure(previous, trial, result):
    before = planner(previous, "release").choose
    current = planner(trial, "trial").native_chooser()
    if current is None:
        raise RuntimeError("Build the bounded search before benchmarking")
    board = result["first"]["board"]
    samples = []
    for turn in result["verified_moves"]:
        side, cell = turn["side"], turn["cell"]
        choices = moves(board, side)
        if side == "B":
            black, white = [sum(1 << i for i, v in enumerate(board) if v == s) for s in "BW"]
            depth, nodes = ctypes.c_int(), ctypes.c_uint()
            times = {"old": [], "new": []}
            targets = {}
            for repeat in range(5):
                for which in (("new", "old") if repeat % 2 else ("old", "new")):
                    start = perf_counter_ns()
                    move = (before(black, white) if which == "old" else
                            current(black, white, 45000, ctypes.byref(depth), ctypes.byref(nodes)))
                    times[which].append((perf_counter_ns() - start) / 1e6)
                    targets[which] = move.bit_length() - 1
                    assert targets[which] in choices
            assert targets["old"] == cell and nodes.value <= 45000
            samples.append(dict(empty=board.count("."), options=len(choices), previous=cell,
                                new=targets["new"], depth=depth.value, nodes=nodes.value,
                                previous_ms=round(median(times["old"]), 3), new_ms=round(median(times["new"]), 3)))
        board = choices[cell]
    assert board == result["last"]["board"]
    return samples


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("previous", "trial", "report", "output"):
        cli.add_argument(arg, type=Path)
    args = cli.parse_args()
    stats = measure(args.previous.resolve(), args.trial.resolve(), read(args.report)["trial"])
    args.output.write_text(json.dumps(stats, indent=2) + "\n")
