"""Time the first 60 recorded maze decisions with the two opening readers."""
import argparse
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import platform
from runpy import run_path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter_ns, process_time_ns

HERE = Path(__file__).resolve().parent
STUDY = run_path(str(HERE / "replay.py"))
REPLAY = STUDY["REPLAY"]


def measure(role, book, kit):
    identity = STUDY["PAIRS"]["identities"]()
    expected = dict(candidate=identity[role], agent_sha256=identity[f"{role}_agent"])
    games = {}
    with TemporaryDirectory() as temp:
        runtime = Path(temp) / "notebook"
        REPLAY["build_runtime"](book, runtime, expected=expected)
        assert sha256((runtime / "agent.py").read_bytes()).hexdigest() == expected["agent_sha256"]
        for board in STUDY["PAIRS"]["BOARDS"]:
            with ExitStack() as stack:
                roots = {label: stack.enter_context(STUDY["inputs"](board, role, label == "optical"))
                         for label in ("baseline", "optical")}
                samples = []
                controls = set()
                for pair in range(9):
                    order = ("baseline", "optical") if pair % 2 == 0 else ("optical", "baseline")
                    times = {}
                    for label in order:
                        agent = REPLAY["LOAD_PLAYER"](book, kit, runtime)
                        wall = perf_counter_ns()
                        cpu = process_time_ns()
                        report = REPLAY["replay_decisions"](
                            agent, expected["candidate"], roots[label], kit, 240, optical_opening=label == "optical")
                        spent = process_time_ns() - cpu
                        elapsed = perf_counter_ns() - wall
                        assert report["status"] == "matched" and report["matching_turns"] == 60
                        controls.add(report["controls_sha256"])
                        times[label] = dict(cpu_ns=spent, wall_ns=elapsed)
                    if pair:
                        samples.append(dict(order=order, times=times))
                assert len(controls) == 1
                games[board] = dict(controls_sha256=controls.pop(), samples=samples)
    return dict(notebook=expected["candidate"], host=platform.system(), machine=platform.machine(),
                python=platform.python_version(), games=games)


def audit():
    results = {}
    for role in STUDY["ROLES"]:
        full = json.loads((HERE / f"timing-{role}.json").read_bytes())
        assert full["notebook"] == STUDY["PAIRS"]["identities"]()[role]
        for board, game in full["games"].items():
            with STUDY["inputs"](board, role, True) as root:
                with (root / "turns.jsonl").open() as turns:
                    opening = [r for r in map(json.loads, turns) if r["frame"] <= 240]
            assert [r["frame"] for r in opening] == list(range(4, 241, 4))
            assert STUDY["transcript"](opening) == game["controls_sha256"]
            samples = game["samples"]
            assert len(samples) == 8
            summary = {}
            for i, sample in enumerate(samples):
                assert sample["order"] == (["optical", "baseline"] if i % 2 == 0 else ["baseline", "optical"])
            for label in ("baseline", "optical"):
                summary[label] = {}
                for clock in ("cpu_ns", "wall_ns"):
                    values = [sample["times"][label][clock] for sample in samples]
                    assert all(isinstance(v, int) and v > 0 for v in values)
                    summary[label][clock.replace("_ns", "_median_ms")] = round(median(values) / 1e6, 2)
            results[f"{board}-{role}"] = summary
    assert len(results) == 4
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="mode", required=True)
    play = commands.add_parser("measure")
    play.add_argument("role", choices=STUDY["ROLES"])
    play.add_argument("book", type=Path)
    play.add_argument("kit", type=Path)
    commands.add_parser("audit")
    args = parser.parse_args()
    result = audit() if args.mode == "audit" else measure(args.role, args.book.resolve(), args.kit.resolve())
    print(json.dumps(result, indent=2))
