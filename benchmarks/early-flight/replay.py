"""Rebuild the frozen trial's emitted files and replay its three verified cameras."""
from argparse import ArgumentParser
from contextlib import chdir, redirect_stdout
from functools import partial
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))
from live import CELLS, digest, read, require, verify_inputs, write


FREEZE = "d97092f35b067bed1e4cf6bf476e715efde40dc1add9debe7e7885618ee2fcdd"
CODE = "066cd910784627ebe6574cbe4fc1b889b2de674f7edc8c76b547e0222334a18f"
CAMERA = "unfamiliar-paddle/camera_replay.py"


def restore(book, reader, expected):
    cells = read(book)
    code = ["".join(c["source"]) for c in cells["cells"] if c["cell_type"] == "code"]
    require(sha256(json.dumps(code).encode()).hexdigest() == CODE, "Frozen notebook code changed")
    modules = {}
    for name, body in run_path(str(reader))["python_cells"](cells):
        with Path(name).open("xb") as dst:
            dst.write(body)
        modules[name] = digest(Path(name))
    require(modules == expected["modules"], "Restored module hashes differ")
    # The pinned penultimate cell prepares the native libraries. The server stays offline.
    scope = {}
    with redirect_stdout(StringIO()):
        exec(compile(code[-2], "<native-helpers>", "exec"), scope)
    built = scope["results"]
    require(len(built) == 8 and all(built.values()), "Missing native helpers")
    return {name: digest(Path(name)) for name in sorted(built)}


def replay(folder, case, trial, registry, camera_turns):
    from agent import Agent
    from gga.protocol import Observation, ToolSpec, validate
    from kaggle_evaluation.core.relay import Client

    practice = read(folder / "practice.json")
    official, = read(folder / "gga_run_details.json")["per_game_results"]
    expected = 5 * case["seconds"] - 1
    require(practice["notebook_sha256"] == trial["notebook"]
            and practice["source_sha256"] == trial["modules"]["agent.py"]
            and practice["seed"] == official["seed"] == case["seed"]
            and practice["practice_seed_salt"] == case["salt"] and practice["practice_date"] == case["date"]
            and practice["game_s"] == official["elapsed_s"] == case["seconds"]
            and practice["steps"] == official["steps"] == expected and official["status"] == "ok",
            "Recording identity or length differs")
    require(not any(practice[k] for k in ("dropped", "agent_errors", "refused"))
            and not any(official["cadence_stats"][k] for k in ("relaunches", "reloads", "replaced", "behind")),
            "Incomplete recorded run")
    timing = verify_inputs(folder, practice, official, registry)
    agent = Agent()
    requests = sha256()
    calls = pictures = 0
    serialize = partial(Client.serialize_request, None)
    for turn, context, packet, tools, _ in camera_turns(folder, expected, serialize):
        obs = Observation(**packet)
        requests.update(bytes.fromhex(context["wire_sha256"]))
        pictures += len(obs.frames)
        reply = agent.step(obs, [ToolSpec(**tool) for tool in tools])
        params = validate(reply.tool, reply.params, obs.info["width"], obs.info["height"])
        calls += 1
        require((reply.tool, params) == (turn["tool"], turn["params"]),
                f"{folder.name} action differs at frame {obs.frame}")
    require(calls == expected and pictures == 4 * calls, "Incomplete replay")
    files = ("camera-requests.jsonl", "pictures.json", "turns.jsonl", "practice.json", "gga_run_details.json")
    return dict(seed=case["seed"], calls=calls, matching_actions=calls, verified_pictures=pictures,
                receipts=timing["receipts"], controls=timing["actions"], ordered_requests=requests.hexdigest(),
                evidence={name: digest(folder / name) for name in files})


def check(lab, kit, benchmarks, local):
    freeze = lab / "freeze.json"
    require(digest(freeze) == FREEZE, "Different freeze manifest")
    plan = read(freeze)
    trial = plan["players"]["trial"]
    files = {str(p.relative_to(kit)): digest(p) for p in kit.rglob("*")
             if p.is_file() and "__pycache__" not in p.parts and ".git" not in p.parts}
    require(sha256(json.dumps(files, sort_keys=True).encode()).hexdigest() == plan["kit"], "Different kit")
    for name, pin in plan["readers"].items():
        require(digest(benchmarks / name) == pin, f"Different reader {name}")
    book = lab / ("trial/sdcp-contest.ipynb" if local else "returned/returned.ipynb")
    if local:
        require(digest(book) == trial["notebook"], "Different local trial")
    helpers = restore(book, benchmarks / CELLS, trial)
    sys.path.insert(0, str(kit))
    from gga import protocol

    require(Path(protocol.__file__).resolve() == kit / "gga/protocol.py", "Different organizer SDK")
    registry = read(kit / "games.json")["games"]["course"]
    camera_turns = run_path(str(benchmarks / CAMERA))["camera_turns"]
    games = {name: replay(lab / "pairs" / (name + "-trial"), case, trial, registry, camera_turns)
             for name, case in plan["cases"].items()}
    loaded = []
    for name, pin in trial["modules"].items():
        module = sys.modules.get(Path(name).stem)
        if module is not None:
            require(Path(module.__file__).resolve() == Path.cwd() / name and digest(Path(name)) == pin,
                    f"Unexpected loaded module {name}")
            loaded.append(name)
    require({"agent.py", "flap_flight.py"} <= set(loaded), "Flight policy not loaded")
    totals = {key: sum(row[key] for row in games.values())
              for key in ("calls", "matching_actions", "verified_pictures", "receipts")}
    require(tuple(totals.values()) == (747, 747, 2988, 744), "Incomplete three-course replay")
    return dict(source="trial" if local else "returned", notebook=digest(book), trial=trial["notebook"],
                freeze_sha256=FREEZE, code_sha256=CODE, modules=trial["modules"], loaded=sorted(loaded),
                native=helpers, kit=plan["kit"], api=protocol.API_VERSION, games=games, **totals)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("lab", "kit", "benchmarks", "output"):
        cli.add_argument(arg, type=Path)
    cli.add_argument("--local", action="store_true", help="Use the pre-upload trial notebook")
    args = cli.parse_args()
    lab, kit, benchmarks = (p.resolve() for p in (args.lab, args.kit, args.benchmarks))
    with TemporaryDirectory() as stage, chdir(stage):
        report = check(lab, kit, benchmarks, args.local)
    write(args.output, report)
    print(report["source"], report["notebook"], report["matching_actions"], "matching actions")
