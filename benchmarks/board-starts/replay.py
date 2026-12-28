"""Check all four frozen board cameras against the local or returned trial notebook."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import chdir
from functools import partial
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))
from play import digest, fingerprint, read, save


FREEZE = "04908f312bf6eb930c9c48a4c87bc0b62ca1e907206d69a1ed4ec241a4a8351e"
CODE = "ce45f01feeb1e5ee5c3159756cb31b9096a72b5c3541462df9088a3432e4bafb"
CELLS = "submission-output/compact-policy-sources/notebook_imports.py"
CAMERA = "unfamiliar-paddle/camera_replay.py"
READERS = {
    CELLS: "bad891f84a8d1cefef1fa8b272dddc952ea4c70feec6ae5f7c219f2afa7710c7",
    CAMERA: "d7fad3b1fa0668f5fcf3e0b5ab4fa9c52e06dd732ac71c937933617c84fa5fdb",
    "notebook-receipts/replay.py": "68f60c7ce9a437c2d1e52ed19d855fcaa0f18a4bdfe6fa375ebaa9a4212d127b",
    "disc-captures/proof.py": "091df0a640430ff56885922a2030b606102ba4e2c74e6b7974c0411b382b7e25",
}


def replay(folder, case, trial, agent_hash, camera_turns):
    from agent import Agent
    from gga.protocol import Observation, ToolSpec, validate
    from kaggle_evaluation.core.relay import Client

    practice = read(folder / "practice.json")
    expected = case["seconds"] * 5 - 1
    assert practice["notebook_sha256"] == trial and practice["source_sha256"] == agent_hash
    assert practice["practice_date"] == case["date"] and practice["practice_seed_salt"] == case["salt"]
    assert practice["seed"] == case["seed"] and practice["game"] == case["game"]
    assert practice["steps"] == expected and practice["game_s"] == case["seconds"]
    assert not any(practice[k] for k in ("agent_errors", "dropped", "refused"))
    player = Agent()
    requests, actions = sha256(), Counter()
    previous = None
    turns = camera_turns(folder, expected, partial(Client.serialize_request, None))
    for frame, (row, context, packet, tools, _) in zip(range(4, 4 * expected + 1, 4), turns, strict=True):
        obs = Observation(**packet)
        assert obs.frame == frame and obs.elapsed_s == frame / 20
        assert [t for t, _ in obs.frames] == [n / 20 for n in range(frame - 3, frame + 1)]
        assert obs.image == obs.frames[-1][1] and [obs.info["width"], obs.info["height"]] == case["viewport"]
        assert all(obs.info[key] == case[key] for key in ("controls", "description"))
        ack = obs.last_action
        if previous is None:
            assert not ack
        else:
            assert ack["tool"] == previous and ack["ok"] is True
            assert frame - 4 < ack["run_frame"] <= ack["received_frame"] <= ack["frame"] == frame
            assert not any(ack.get(k) for k in ("error", "notice", "dropped", "replaced"))
        reply = player.step(obs, [ToolSpec(**tool) for tool in tools])
        params = validate(reply.tool, reply.params, *case["viewport"])
        assert (reply.tool, params) == (row["tool"], row["params"]), (folder.name, frame)
        previous = reply.tool
        actions[reply.tool] += 1
        requests.update(bytes.fromhex(context["wire_sha256"]))
    count = sum(actions.values())
    files = ("camera-requests.jsonl", "turns.jsonl", "pictures.json", "practice.json")
    return dict(seed=case["seed"], calls=count, matching_actions=count, verified_pictures=4 * count,
                receipts=count - 1, controls=dict(actions), ordered_requests=requests.hexdigest(),
                evidence={name: digest(folder / name) for name in files})


def check(lab, benchmarks, local):
    assert digest(lab / "freeze.json") == FREEZE
    plan = read(lab / "freeze.json")
    trial = plan["notebooks"]["trial"]
    assert digest(Path(__file__).with_name("play.py")) == plan["source"]
    for path, pin in READERS.items():
        assert digest(benchmarks / path) == pin, path
    for name, case in plan["cases"].items():
        assert fingerprint(lab / "kits" / name) == case["kit"], name
    kit = lab / "kits/walk"
    book = lab / ("trial/sdcp-contest.ipynb" if local else "returned/returned.ipynb")
    if local:
        assert digest(book) == trial
    code = ["".join(c["source"]) for c in read(book)["cells"] if c["cell_type"] == "code"]
    assert sha256(json.dumps(code).encode()).hexdigest() == CODE
    stage = Path.cwd()
    receipts = run_path(str(benchmarks / "notebook-receipts/replay.py"))
    modules = receipts["restore"](book, benchmarks / CELLS, stage)
    sys.path[:0] = [str(stage), str(kit)]
    compile_helpers = run_path(str(benchmarks / "disc-captures/proof.py"))["compile_helpers"]
    helpers = compile_helpers(code[-2])
    assert len(modules) == 34 and len(helpers) == 8
    camera_turns = run_path(str(benchmarks / CAMERA))["camera_turns"]
    games = {name: replay(lab / "pairs" / (name + "-trial"), case, trial, modules["agent.py"], camera_turns)
             for name, case in plan["cases"].items()}
    loaded = receipts["loaded_files"](stage, modules, kit)
    assert {"agent.py", "crate_puzzle.py", "column_game.py", "disc_board.py", "minefield.py"} <= loaded.keys()
    totals = {key: sum(g[key] for g in games.values())
              for key in ("calls", "matching_actions", "verified_pictures", "receipts")}
    assert tuple(totals.values()) == (496, 496, 1984, 492)
    return dict(source="trial" if local else "returned", notebook=digest(book), trial=trial,
                freeze_sha256=FREEZE, code_sha256=CODE, modules=modules, loaded=sorted(loaded),
                native=helpers, readers=READERS, games=games, **totals)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("lab", "benchmarks", "output"):
        cli.add_argument(arg, type=Path)
    cli.add_argument("--local", action="store_true", help="Replay the original trial before download")
    args = cli.parse_args()
    if not __debug__ or not sys.flags.isolated or not sys.dont_write_bytecode:
        cli.error("Use -I -B with assertions enabled")
    lab, benchmarks = args.lab.resolve(), args.benchmarks.resolve()
    with TemporaryDirectory() as stage, chdir(stage):
        report = check(lab, benchmarks, args.local)
    save(args.output, report)
    print(report["source"], report["matching_actions"], "identical actions")
