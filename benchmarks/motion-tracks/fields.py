"""Replay each missed opening, changing the two instruction fields independently."""
from argparse import ArgumentParser
from contextlib import chdir
from copy import deepcopy
from inspect import unwrap
from itertools import product
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


def check(packet, tools, controls, goal, validate):
    from agent import Agent
    from gga.protocol import Observation, ToolSpec
    from targeting import target_intent

    target_code = unwrap(target_intent).__code__
    observed = []

    def record(frame, event, value):
        if event == "return" and frame.f_code is target_code:
            observed.append(value._asdict() if value else None)

    obs = Observation(**deepcopy(packet))
    obs.info.update(controls=controls, description=goal)
    sys.setprofile(record)
    try:
        reply = Agent().step(obs, [ToolSpec(**item) for item in tools])
    finally:
        sys.setprofile(None)
    params = validate(reply.tool, reply.params, obs.info["width"], obs.info["height"])
    return dict(controls=controls, description=goal, target_checks=observed, tool=reply.tool, params=params)


def compare(args):
    base = args.archive
    util = run_path(str(Path(__file__).with_name("wording_control.py")))
    read, digest = util["read"], util["digest"]
    assert digest(base / "registration.json") == util["ORIGINAL"]
    plan = read(base / "registration.json")
    assert digest(args.book) == plan["books"]["trial"]
    grades = read(base / "results.json")
    assert grades["registration"] == util["ORIGINAL"]
    restore = run_path(str(args.benchmarks / "notebook-receipts/replay.py"))
    helpers = run_path(str(args.benchmarks / "board-starts/replay.py"))
    modules = restore["restore"](args.book, args.benchmarks / helpers["CELLS"], Path.cwd())
    assert modules == plan["agents"]["trial"]
    code = ["".join(c["source"]) for c in read(args.book)["cells"] if c["cell_type"] == "code"]
    compile_helpers = run_path(str(args.benchmarks / "disc-captures/proof.py"))["compile_helpers"]
    assert len(compile_helpers(code[-2])) == 8
    driver = run_path(str(base / "grade.py"))
    _, camera, serialize, validate = driver["readers"](args.benchmarks, args.kit)
    sys.path.insert(0, str(Path.cwd()))
    games = {}
    for game in ("ochre", "plum"):
        folder = base / "pairs" / (game + "-trial")
        card = grades["games"][game]["players"]["trial"]
        assert all(digest(folder / path) == sig for path, sig in card["evidence"].items())
        row, context, packet, tools, _ = next(camera(folder, card["steps"], serialize))
        assert row["frame"] == packet["frame"] == 4 and len(packet["frames"]) == 4
        brief = packet["info"]
        action, objective = util["SHORT"][game]
        variants = product((brief["controls"], action), (brief["description"], objective))
        replies = [check(packet, tools, c, g, validate) for c, g in variants]
        assert all(replies[0][field] == row[field] for field in ("tool", "params"))
        games[game] = dict(original_request=context["wire_sha256"], tests=replies)
    restore["loaded_files"](Path.cwd(), modules, args.kit)
    return dict(registration=util["ORIGINAL"], notebook=digest(args.book), games=games)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for key in ("archive", "benchmarks", "kit", "book"):
        parser.add_argument(key, type=lambda value: Path(value).resolve())
    args = parser.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Use python -I -B with assertions enabled")
    with TemporaryDirectory() as temp, chdir(temp):
        print(json.dumps(compare(args), indent=2, sort_keys=True))
