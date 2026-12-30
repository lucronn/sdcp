"""Replay both recorded paths with the same installed player and direct controls."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


def measure(args):
    rounds = args.benchmarks / "round-entry"
    reader = Path(__file__).with_name("compare.py")
    assert sha256(reader.read_bytes()).hexdigest() == "24bfe1393ea9182b03b458704e9c9466111a6089675f7ab2c75f38b041a097af"
    paired = run_path(str(reader))
    path = rounds / "short-press/study.py"
    assert sha256(path.read_bytes()).hexdigest() == paired["SHORT_PRESS"]
    study = run_path(str(path))
    load = study["load"]
    live = load(rounds / "named-controls/live.py", paired["LIVE"])
    camera = load(args.benchmarks / "unfamiliar-paddle/camera_replay.py", paired["CAMERA"]).camera_turns
    grader = load(rounds / "round-clauses/blind.py", study["GRADER"])
    opening = load(rounds / "single-opening/opening.py", grader.OPENING)
    inspect = load(rounds / "named-controls/language.py", grader.LANGUAGE).inspect
    outcome = json.loads((args.out / "outcome.json").read_bytes())
    summary = live.read(args.out / "summary.json", outcome["summary"])
    plan = live.read(args.out / "registration.json", summary["registration"])
    args.cases = plan["games"]
    args.pin = outcome["players"][args.player]
    opening.installed(args)
    from agent import Agent
    from gga.protocol import ToolSpec
    from evidence import Recordings

    game = paired["GAME"]
    case = args.cases[game]
    original = case["registry"]["controls"]
    direct = case["usual_controls"]
    first = direct.replace(" or retry after game over", "")
    assert first != direct
    instructions = dict(registered=original, start=first, retry=direct)
    arms = {}
    for role in ("parent", "candidate"):
        live_arm = summary["games"][game]["live"][role]
        record = live.read(args.out / "episodes" / game / f"{role}.json", live_arm["report"])
        stream = paired["recording"](args, role, record, Recordings(args.benchmarks), camera, opening)
        players = {label: Agent() for label in instructions}
        paths = {}
        for turn, packet, tools in stream:
            request = packet, [ToolSpec(**t) for t in tools]
            if packet["frame"] == 4:
                for label, controls in instructions.items():
                    result = inspect(opening.step, request, controls)
                    paths[label] = dict(opening=result, matched=0, difference=None)
            for label, controls in instructions.items():
                path = paths[label]
                if path["difference"] is not None:
                    # Observations after a different action belong only to the recorded path.
                    continue
                action = opening.step(players[label], request, controls)
                if action != turn["action"]:
                    path["difference"] = dict(frame=packet["frame"], seconds=packet["elapsed_s"],
                                              request=turn["request"], recorded=turn["action"], alternate=action)
                else:
                    path["matched"] += 1
        if role == args.player:
            assert paths["registered"]["matched"] == 299
        arms[role] = paths

    return dict(player=args.pin, game=game, summary=outcome["summary"], instructions=instructions, arms=arms)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("benchmarks", "kit", "build", "out"):
        cli.add_argument(name, type=lambda p: Path(p).resolve())
    cli.add_argument("player", choices=("parent", "candidate"))
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    print(json.dumps(measure(cli.parse_args()), indent=2, allow_nan=False))
