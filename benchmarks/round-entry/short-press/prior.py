"""Replay the two missed openings, exercise near misses and grade the previous panel."""
from argparse import ArgumentParser
from contextlib import closing
from functools import partial
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def first(bench, folder, name, arm, text):
    from evidence import Recordings
    from gga import protocol
    from kaggle_evaluation.core.relay import Client

    path = folder / "episodes" / name / "candidate.tar.xz"
    assert digest(path) == arm["archive"]["sha256"]
    assert arm["calls"] == {"skip": 299}
    camera = run_path(str(bench / "unfamiliar-paddle/camera_replay.py"))["camera_turns"]
    with TemporaryDirectory() as scratch:
        dest = Path(scratch) / "camera"
        assert Recordings(bench).restore(path, ["candidate"], dest) == arm["archive"]["pictures"]
        with closing(camera(dest / "candidate", 299, partial(Client.serialize_request, None))) as turns:
            turn, context, packet, tools, _ = next(turns)
    assert turn["frame"] == 4 and turn["tool"] == "skip"
    assert packet["info"]["controls"] == text
    return context["wire_sha256"], (packet, [protocol.ToolSpec(**tool) for tool in tools])


def verify(args):
    rounds = args.benchmarks / "round-entry"
    folder = rounds / "repeated-controls"
    assert digest(folder / "freeze.json") == "4e3552e1e182e98838129583942820b7d929e22b79387e8acf3887cec7bae22d"
    assert digest(folder / "outcome.json") == "a04e293ed2b84b49d04148650455d432590ed6441bdee271453c99ae2f18397e"
    runner = rounds / "round-clauses/blind.py"
    assert digest(runner) == "dca3c5125371c24fc56aeda7fb39b1e1c9b01fa547205411577ed583004614de"
    grader = run_path(str(runner))
    load = grader["pinned"]
    old = json.loads((folder / "freeze.json").read_bytes())
    outcome = json.loads((folder / "outcome.json").read_bytes())
    summary = load(folder / "summary.json", outcome["summary"])
    plan = load(folder / "registration.json", summary["registration"])
    previous = load(folder / "held-candidate.json", outcome["held"]["candidate"])
    evaluate = grader["evaluate"]
    evaluate.__globals__.update(HEADS=old["heads"], MIXED=old["deck"])
    args.root = folder
    current = evaluate(args)
    for before, after in zip(previous["results"], current["results"], strict=True):
        assert (before["id"], before["suite"]) == (after["id"], after["suite"])
        if before["matched"]:
            assert before == after, before["id"]

    from agent import Agent
    step = run_path(str(rounds / "single-opening/opening.py"))["step"]
    inspect = run_path(str(rounds / "named-controls/language.py"))["inspect"]
    responses = {}
    for game in ("rwheel", "notturn"):
        case = plan["games"][game]
        text = case["registry"]["controls"]
        wire, packet = first(args.benchmarks, folder, game, summary["games"][game]["live"]["candidate"], text)
        direct = inspect(step, packet, case["usual_controls"])
        assert direct["action"] == ["press_key", {"key": "Space", "hold_ms": 100}]
        assert direct["policy"] == "retry" and inspect(step, packet, text) == direct
        responses[game] = dict(wire=wire, response=direct)
        raw, tools = packet
        assert step(Agent(), (raw, [t for t in tools if t.name != "press_key"]), text) == ["skip", {}]
        assert step(Agent(), packet, text, frames=raw["frames"][1:]) == ["skip", {}]

    cases = []
    for key in ("X", "Enter", "7", "Space"):
        for legend in ("[Tap] Turn", f"Tap {key} to turn."):
            def reply(line):
                controls = f"{key} is the only button. {line}\n{legend}"
                return inspect(step, packet, controls)

            retry = reply(f"Press {key} to start or retry.")
            single = reply(f"Press {key} to start.")
            assert retry["policy"] == "retry" and single["policy"] == "first"
            for line in (
                f"Tap {key} briefly to begin play.",
                f"Quickly press {key} to start your run.",
                f"A short press of {key} starts play.",
            ):
                assert reply(line) == single, line
                assert reply(line + " Repeat after each loss for a new round.") == retry, line
                cases.append(line)
            for line in (
                f"Double tap {key} briefly to start.",
                f"Hold {key} briefly to begin play.",
                f"Tap {key} twice to start playing.",
                f"Press {key} briefly to start after the signal.",
                f"Never briefly tap {key} to start.",
                f"Press {key} briefly to choose a game.",
                f"At game over, quickly press {key} for another round.",
                f"One press on {key} starts play, but only on green.",
                f"Press {key} briefly to start and wait for the light before playing.",
                f"Tap {key} to start and, after a loss, press Z for another game.",
                f"Tap {key} briefly to start. After a loss, press Enter and X to play again.",
                f"Tap {key} briefly to start and once after a loss to pause.",
            ):
                actual = reply(line)
                assert actual == {"action": ["skip", {}], "policy": None}, (line, actual)
                cases.append(line)
    assert len(cases) == 120
    return dict(panel=current, openings=responses, variants=48, rejected=96, incomplete=4)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("benchmarks", "kit", "build"):
        parser.add_argument(name, type=lambda p: Path(p).resolve())
    parser.add_argument("pin")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Run python -I -B with assertions enabled")
    print(json.dumps(verify(parser.parse_args()), indent=2, allow_nan=False))
