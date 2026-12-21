"""Compare the complete released racing participant with a bounded car-density read."""
import argparse
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
import os
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
from time import thread_time_ns

ARCHIVE_SHA = "9879306d00d1a1dae0b38ba77f387c149b3aa5604618ba5a11b22a9e8c0fe669"
RACES = ("mac-installed", "linux-installed")
ROLES = ("parent", "candidate")
HERE = Path(__file__).resolve().parent
BENCHMARKS = HERE.parents[1]
PREVIOUS = BENCHMARKS / "numbered-tiles/exact-cell-reads"
BUILDER = BENCHMARKS / "numbered-tiles/portable-digits/browser-regular"


def module(name, path):
    spec = spec_from_file_location(name, path)
    result = module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def load(path):
    return json.loads(path.read_bytes())


def save(path, value):
    path.write_text(json.dumps(value, separators=(",", ":")) + "\n")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def signature(value):
    return sha256(json.dumps(value, separators=(",", ":"), sort_keys=True).encode()).hexdigest()


def unpack(directory):
    source = HERE.parent / "next-refill/races.tar.xz"
    assert digest(source) == ARCHIVE_SHA
    with tarfile.open(source) as archive:
        archive.extractall(directory, filter="data")


def packet_loader():
    return module("archived_race_packets", HERE.parent / "color-planes/measure.py").load_packets


def worker(modules, sdk, game, destination):
    if hasattr(os, "sched_getaffinity"):
        os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    sys.path[:0] = [str(modules), str(sdk)]
    import agent
    from gga.protocol import Observation, tools

    assert Path(agent.__file__).resolve().parent == modules
    assert len(list(modules.glob("*.so"))) == 6
    assert agent.change_scan.plane_reader() and agent.native_supported_pixels()
    packets = packet_loader()(game)
    player = agent.Agent()
    read_car = agent.track_player
    readings = []
    reader_time = 0

    def measure_car(ink, filled, near=None):
        nonlocal reader_time
        start = thread_time_ns()
        value = read_car(ink, filled, near)
        reader_time += thread_time_ns() - start
        readings.append(value)
        return value

    agent.track_player = measure_car
    rows = []
    reader_times = []
    total_times = []
    for packet, _, _ in packets:
        observation = Observation(packet.image, packet.elapsed_s, packet.info, frames=packet.frames,
                                  held=packet.held, last_action=packet.last_action,
                                  frame=packet.frame, program=packet.program)
        catalog = tools(packet.info["width"], packet.info["height"])
        readings = []
        reader_time = 0
        start = thread_time_ns()
        action = player.step(observation, catalog)
        total_times.append(thread_time_ns() - start)
        reader_times.append(reader_time)
        rows.append([packet.frame, sha256(packet.image).hexdigest(), readings, action.tool, action.params])
    save(destination, {"agent": digest(Path(agent.__file__)), "rows": rows,
                       "reader_ns": reader_times, "participant_ns": total_times})


def summarize(data, source):
    packets = packet_loader()
    ids = load(HERE / "frozen.json")
    assert data["identities"] == ids and data["archive"] == ARCHIVE_SHA
    control = load(PREVIOUS / "frozen.json")
    assert data["agents"] == {"parent": control["agent"], "candidate": ids["agent"]}
    assert ids["parent"] == control["candidate"]
    assert data["wire"] == module("frozen_protocol", PREVIOUS / "measure.py").WIRE_SHA
    assert set(data["runs"]) == set(RACES)
    boards = {}
    for race in RACES:
        original = packets(source / race)
        assert len(original) == 449
        expected = [[o.frame, sha256(o.image).hexdigest(), tool, params] for o, tool, params in original]
        totals = {key: {role: [] for role in ROLES} for key in ("reader_ns", "participant_ns")}
        all_equal = True
        matches = {}
        pairs = data["runs"][race]
        assert len(pairs) == data["pairs"]
        for index, pair in enumerate(pairs):
            assert pair["order"] == list(ROLES if index % 2 == 0 else ROLES[::-1])
            rows = {}
            for role in ROLES:
                sample = pair[role]
                assert sample["agent"] == data["agents"][role]
                rows[role] = data["traces"][race][role]
                assert sample["trace"] == signature(rows[role]) and len(rows[role]) == len(expected)
                assert all(row[:2] == ref[:2] for row, ref in zip(rows[role], expected, strict=True))
                matches[role] = sum(row[3:] == ref[2:] for row, ref in zip(rows[role], expected, strict=True))
                for key in totals:
                    values = sample[key]
                    assert len(values) == len(original)
                    totals[key][role].append(sum(values))
                for row, reader, whole in zip(rows[role], sample["reader_ns"], sample["participant_ns"], strict=True):
                    assert whole > 0 and 0 <= reader <= whole and bool(row[2]) == bool(reader)
            all_equal &= rows["parent"] == rows["candidate"]
        board = {"turns": len(original), "historical_action_matches": matches, "identical": all_equal}
        for key, arms in totals.items():
            before, after = [median(arms[role]) for role in ROLES]
            board[key] = {"parent_ms": before/1e6, "candidate_ms": after/1e6,
                          "savings": 1 - after/before,
                          "paired_wins": sum(a > b for a, b in zip(arms["parent"], arms["candidate"], strict=True))}
        board["passed"] = all_equal and board["reader_ns"]["savings"] >= .40 and board["participant_ns"]["savings"] >= .05
        boards[race] = board
    return {"races": boards, "qualified_for_live": data["os"] == "Linux" and data["pairs"] == 9
            and all(r["passed"] for r in boards.values())}


def verify(data):
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        unpack(root)
        assert data["summary"] == summarize(data, root)
    return data["summary"]


def measure(out, pairs, wire_file):
    ids = load(HERE / "frozen.json")
    assert load(PREVIOUS / "frozen.json")["candidate"] == ids["parent"]
    assert digest(HERE / "practice-source.tar.gz") == ids["source"]
    sys.path.insert(0, str(BUILDER))
    from board_profile import stage
    from rebuild import build
    setup = module("frozen_contest_wire", PREVIOUS / "measure.py")
    out.mkdir(parents=True, exist_ok=False)
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        source = root / "recording"
        unpack(source)
        sdk = root / "sdk"
        setup.prepare_wire(sdk, wire_file)
        agents = {}
        for role, folder in (("parent", PREVIOUS), ("candidate", HERE)):
            book = root / (role + ".ipynb")
            build(folder / "practice-source.tar.gz", root / role, book, ids[role])
            modules = stage(book, root / (role + "-modules"))
            cell = next(c for c in load(book)["cells"] if c["id"] == "native-helpers")
            subprocess.run([sys.executable, "-c", "".join(cell["source"])], cwd=modules, check=True)
            agents[role] = digest(modules / "agent.py")
            assert agents[role] == load(folder / "frozen.json")["agent"]
        result = {"identities": ids, "agents": agents, "wire": setup.WIRE_SHA,
                  "archive": ARCHIVE_SHA, "os": platform.system(), "arch": platform.machine(),
                  "python": platform.python_version(), "pairs": pairs, "runs": {}, "traces": {}}
        for race in RACES:
            trace = result["traces"][race] = {}
            runs = result["runs"][race] = []
            for index in range(pairs):
                order = ROLES if index % 2 == 0 else ROLES[::-1]
                pair = {"order": list(order)}
                for role in order:
                    raw = out / f"{race}-{index}-{role}.json"
                    subprocess.run([sys.executable, __file__, "worker", root / (role + "-modules"), sdk,
                                    source / race, raw], check=True)
                    sample = load(raw)
                    rows = sample.pop("rows")
                    if role not in trace:
                        trace[role] = rows
                    elif trace[role] != rows:
                        raise ValueError(f"{race} {role} changed replies across identical replays")
                    sample["trace"] = signature(rows)
                    pair[role] = sample
                runs.append(pair)
        result["summary"] = summarize(result, source)
        save(out / "timings.json", result)
        print(json.dumps(result["summary"], indent=2))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="operation", required=True)
    run = commands.add_parser("measure")
    run.add_argument("out", type=Path)
    run.add_argument("--pairs", type=int, default=9, choices=range(1, 10))
    run.add_argument("--wire", type=Path)
    check = commands.add_parser("verify")
    check.add_argument("file", type=Path)
    work = commands.add_parser("worker")
    for field in ("modules", "sdk", "game", "destination"):
        work.add_argument(field, type=lambda s: Path(s).resolve())
    args = vars(cli.parse_args())
    operation = args.pop("operation")
    if operation == "worker":
        worker(**args)
    elif operation == "verify":
        print(json.dumps(verify(load(args["file"])), indent=2))
    else:
        measure(args["out"].resolve(), args["pairs"], args["wire"])
