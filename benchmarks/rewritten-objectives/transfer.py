"""Recheck the organizer requests and stop a rewritten game at the first divergent reply."""
from argparse import ArgumentParser
from contextlib import chdir
from copy import deepcopy
from functools import partial
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns


CASES = ("walk", "columns", "discs", "field", "trail", "ring", "shade", "numbers")
BUTTON = {"walk", "columns", "discs", "field"}
PARENT = "54c8672caa5419f038d5e2ef8ccc1e2b948b469c66ed79ab61b4be2705c8c08c"
CELL_READER = "submission-output/compact-policy-sources/notebook_imports.py"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def recorded(name, folder, reader):
    from kaggle_evaluation.core.relay import Client

    previous = None
    wire = sha256()
    packets = []
    reader_rows = reader(folder, 40, partial(Client.serialize_request, None))
    for tick, (row, context, raw, tools, _) in zip(range(4, 161, 4), reader_rows, strict=True):
        assert row["frame"] == raw["frame"] == tick and raw["elapsed_s"] == tick / 20
        info = raw["info"]
        assert info["fps"] == 20 and info["grid_frames"] == 4
        assert not any(info.get(field) for field in ("game_id", "title", "genre", "game"))
        assert [t for t, _ in raw["frames"]] == [f / 20 for f in range(tick - 3, tick + 1)]
        assert raw["frames"][-1][1] == raw["image"]
        if previous:
            ack = raw["last_action"]
            assert ack["ok"] is True and ack["tool"] == previous and ack["frame"] == tick
            assert tick - 4 < ack["run_frame"] <= ack["received_frame"] <= tick
            assert not any(ack.get(k) for k in ("error", "notice", "replaced", "dropped"))
            initial = packets[0][0]["info"]
            assert info == dict(initial, remaining_s=info["remaining_s"])
            assert info["remaining_s"] < packets[-1][0]["info"]["remaining_s"]
        previous = row["tool"]
        wire.update(bytes.fromhex(context["wire_sha256"]))
        packets.append((raw, tools, (row["tool"], row["params"])))
    moves = sum(action[0] != "skip" for _, _, action in packets)
    assert moves > int(name in BUTTON)
    return packets, wire.hexdigest(), moves


def evaluate(packets, description):
    from agent import Agent
    from gga.protocol import Observation, ToolSpec, validate

    player = Agent()
    times = []
    for fields, tools, expected in packets:
        packet = deepcopy(fields)
        packet["info"]["description"] = description
        obs = Observation(**packet)
        catalog = [ToolSpec(**tool) for tool in tools]
        start = perf_counter_ns()
        action = player.step(obs, catalog)
        times.append((perf_counter_ns() - start) / 1e6)
        args = validate(action.tool, action.params, obs.info["width"], obs.info["height"])
        if (action.tool, args) != expected:
            return dict(matched=False, frame=fields["frame"], expected=expected,
                        actual=[action.tool, args]), times
    return dict(matched=True, decisions=len(packets)), times


def replay(benchmarks, openings, kit, book, challenge):
    stage = Path.cwd()
    receipts = run_path(str(benchmarks / "notebook-receipts/replay.py"))
    modules = receipts["restore"](book, benchmarks / CELL_READER, stage)
    sys.path[:0] = [str(stage), str(kit)]
    source = ["".join(c["source"]) for c in read(book)["cells"] if c["cell_type"] == "code"]
    compile_helpers = run_path(str(benchmarks / "disc-captures/proof.py"))["compile_helpers"]
    helpers = compile_helpers(source[-2])
    assert len(helpers) == 8 and len(modules) == 34
    reader = run_path(str(benchmarks / "unfamiliar-paddle/camera_replay.py"))["camera_turns"]
    objectives = read(challenge) if challenge else dict.fromkeys(CASES, [])
    assert set(objectives) == set(CASES)
    rows, timings = {}, []
    for name in CASES:
        packets, wire, moves = recorded(name, openings / name, reader)
        original = packets[0][0]["info"]["description"]
        reference, _ = evaluate(packets, original)
        assert reference["matched"], (name, reference)
        alternatives = objectives[name]
        assert original not in alternatives and all(type(s) is str and s.strip() for s in alternatives)
        assert len(set(alternatives)) == len(alternatives) == (6 if challenge else 0)
        attempts = []
        for description in alternatives:
            result, costs = evaluate(packets, description)
            attempts.append(result)
            timings.extend(costs)
        successes = sum(r["matched"] for r in attempts)
        rows[name] = dict(original=original, reference=reference, moves=moves, requests=wire,
                          successes=successes, trials=attempts)
        print(name, moves, successes, flush=True)
    loaded = receipts["loaded_files"](stage, modules, kit)
    times = sorted(timings)
    return dict(notebook=digest(book), code=sha256(json.dumps(source).encode()).hexdigest(),
                challenge=digest(challenge) if challenge else None, inputs=digest(Path(__file__)),
                protocol=digest(kit / "gga/protocol.py"), loaded=loaded, helpers=helpers,
                cases=rows, total=sum(r["successes"] for r in rows.values()),
                calls=len(times), p95_ms=times[int(.95 * len(times))] if times else None)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("benchmarks", "openings", "kit", "notebook", "output"):
        cli.add_argument(name, type=lambda s: Path(s).resolve())
    cli.add_argument("--challenge", type=lambda s: Path(s).resolve())
    args = cli.parse_args()
    if not __debug__ or not sys.flags.isolated or not sys.dont_write_bytecode:
        cli.error("Use -I -B with assertions enabled")
    if not args.challenge:
        assert digest(args.notebook) == PARENT
    with TemporaryDirectory() as folder, chdir(folder):
        result = replay(args.benchmarks, args.openings, args.kit, args.notebook, args.challenge)
    with args.output.open("x") as out:
        print(json.dumps(result, indent=2, allow_nan=False), file=out)
    print("Independent rewrites matched:", result["total"])
