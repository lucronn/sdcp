"""Compare the NOTTURN recording with the direct retry instruction on the same requests."""

from argparse import ArgumentParser
from collections import Counter
from functools import partial
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


SHORT_PRESS = "67c974d28caa2f6bd4bc14948349a0c79a09be6d79af5f8a559781bffa7d3de8"
LIVE = "a4d78d9749847df01661f06146ec08c50109078e141f11134ac3a6d8a1edfedb"
CAMERA = "d7fad3b1fa0668f5fcf3e0b5ab4fa9c52e06dd732ac71c937933617c84fa5fdb"
GAME = "notturn"


def recording(args, role, report, reader, camera, opening):
    from kaggle_evaluation.core.relay import Client

    path = args.out / "episodes" / GAME / f"{role}.tar.xz"
    card = report["recorded"]
    archive = report["archive"]
    assert archive["roles"] == 1 and path.stat().st_size == archive["bytes"]
    registry = args.cases[GAME]["registry"]
    wires, calls = sha256(), Counter()
    with TemporaryDirectory() as scratch:
        root = Path(scratch) / "camera"
        assert reader.restore(path, [role], root) == archive["pictures"]
        opening.panel["verify_files"](root / role, card["evidence"])
        stream = camera(root / role, card["steps"], partial(Client.serialize_request, None))
        for index, (turn, context, packet, tools, _) in enumerate(stream, 1):
            assert packet["frame"] == index * 4 and packet["elapsed_s"] == index / 5
            info = packet["info"]
            assert all(info[key] == registry[key] for key in ("controls", "description"))
            wire = context["wire_sha256"]
            wires.update(bytes.fromhex(wire))
            calls[turn["tool"]] += 1
            action = [turn["tool"], turn["params"]]
            yield dict(request=wire, action=action, relay_ms=turn["relay_ms"]), packet, tools
    assert wires.hexdigest() == card["ordered_requests"] and calls == card["calls"]


def compare(args):
    rounds = args.benchmarks / "round-entry"
    path = rounds / "short-press/study.py"
    assert sha256(path.read_bytes()).hexdigest() == SHORT_PRESS
    press = run_path(str(path))
    load = press["load"]
    study = load(rounds / "round-clauses/study.py", press["ROUND_CLAUSES"])
    grader = load(rounds / "round-clauses/blind.py", press["GRADER"])
    opening = load(rounds / "single-opening/opening.py", grader.OPENING)
    inspect = load(rounds / "named-controls/language.py", grader.LANGUAGE).inspect
    camera = load(args.benchmarks / "unfamiliar-paddle/camera_replay.py", CAMERA).camera_turns
    live = load(rounds / "named-controls/live.py", LIVE)
    installed = opening.installed(args)
    from agent import Agent
    from gga.protocol import ToolSpec

    summary = live.digest(args.out / "summary.json")
    panel = live.read(args.out / "summary.json", summary)
    plan = live.read(args.out / "registration.json", panel["registration"])
    frozen = live.read(args.out / "freeze.json", plan["freeze"])
    args.pins = dict(parent=study.PARENT, candidate=args.pin)
    assert panel["freeze"] == plan["freeze"]
    assert panel["players"] == plan["players"] == frozen["players"] == args.pins
    args.cases = plan["games"]
    case = args.cases[GAME]
    controls, usual = case["registry"]["controls"], case["usual_controls"]
    original = live.read(rounds / "restart-phrases/transfer/registration.json", study.REGISTRATION)
    assert controls != usual == original["games"][GAME]["usual_controls"]

    # Recompute the common picture prefix and the first different input from both ledgers.
    tools = live.helpers(args)
    pair = live.summarize_game(args, tools, GAME, Counter())
    published = panel["games"][GAME]
    assert pair["comparison"] == published["comparison"] and pair["seed"] == published["seed"]
    arms = {}
    streams = []
    for role in study.ROLES:
        arm = published["live"][role]
        assert pair["live"][role]["report"] == arm["report"]
        report = live.read(args.out / "episodes" / GAME / f"{role}.json", arm["report"])
        card = report["recorded"]
        assert report["archive"] == arm["archive"] and card["calls"] == arm["calls"]
        assert arm["points"] == {s: card["scores"][s]["points"] for s in ("30", "60")}
        assert card["steps"] == 299 and card["receipts"] == 298 and card["pictures"] == 1196
        if role == "candidate":
            assert card["agent"] == installed["modules"]["agent.py"]
        arms[role] = dict(ordered_requests=card["ordered_requests"],
                          skips=card["calls"].get("skip", 0), points=arm["points"])
        streams.append(recording(args, role, report, tools.reader, camera, opening))

    registered, direct = Agent(), Agent()
    first_difference = None
    matched = 0
    for parent_turn, candidate_turn in zip(*streams, strict=True):
        parent = parent_turn[0]
        candidate, packet, catalog = candidate_turn
        frame = packet["frame"]
        request = packet, [ToolSpec(**item) for item in catalog]
        if frame == 4:
            arms["parent"]["first"], arms["candidate"]["first"] = parent, candidate
            assert parent["request"] == candidate["request"]
            policy = inspect(opening.step, request, usual)
            assert policy["policy"] == "retry" and inspect(opening.step, request, controls) == policy
            assert policy["action"] == ["press_key", {"key": "Space", "hold_ms": 100}]
        if first_difference is None and parent["action"] != candidate["action"]:
            first_difference = dict(frame=frame, seconds=packet["elapsed_s"], parent=parent, candidate=candidate)

        # A different reply would invalidate all later observations for that player.
        actual = opening.step(registered, request, controls)
        assert actual == candidate["action"], (frame, actual, candidate)
        alternate = opening.step(direct, request, usual)
        assert alternate == actual, (frame, usual, alternate, actual)
        matched += 1
    assert matched == 299
    assert (first_difference and first_difference["frame"]) == pair["comparison"]["first_exact_difference"]
    return dict(game=GAME, seed=case["seed"], players=args.pins, registration=panel["registration"],
                summary=summary, controls=controls, usual_controls=usual, opening=policy,
                replayed=matched, matched=matched, passed=True, first_difference=first_difference, live=arms)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__, allow_abbrev=False)
    for key in ("benchmarks", "kit", "build"):
        cli.add_argument(key, type=lambda p: Path(p).resolve(), metavar=key.upper())
    cli.add_argument("pin", metavar="PIN")
    cli.add_argument("out", type=lambda p: Path(p).resolve(), metavar="EVIDENCE")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    print(json.dumps(compare(cli.parse_args()), indent=2, allow_nan=False))
