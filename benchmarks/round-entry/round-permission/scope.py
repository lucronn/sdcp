"""Reproduce the last six misses and check which action each condition permits."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


POSITIVE = (
        "Whether it’s your first round or a retry after losing, press {key} once.",
        "Tap {key} for both the initial run and a fresh attempt.",
        "One press of {key} starts play, whether for a replay or your first round.",
        "If you lose, tap {key} to try again. Press {key} to begin.",
        "Tap {key} to try again after a loss or to start the first game.",
        "Press {key} to begin. Once you are out of lives, do the same.",
        "Tap {key} to start. After defeat, another starts a fresh run.",
        "To begin play, press {key}. If you fall short, press it again to retry.",
        "Press {key} once to play. After a loss, a single tap starts another.",
        "Press {key} to start your first match or replay the lost match."
)
NEGATIVE = (
        "If you lose, press {key} to retry.",
        "When you are out, tap {key}, to start.",
        "Tap {key} to retry after losing or wait for a signal to start.",
        "Whether it is your first game or a restart, hold {key} down.",
        "Press {key} twice for both your first run and a fresh attempt.",
        "Tap {key} for your first game or a retry after the bell.",
        "Whether it is your first round or a retry, tap {key} after the countdown.",
        "After a loss, tap {other} to retry. Press {key} to start.",
        "After a loss, press {key} to restart. Hold {key} to begin.",
        "When you are out, tap {key} again. Start with {other}.",
        "Tap {key} for your first turn or an extra move.",
        "After a loss another starts a fresh attempt."
)


def pinned(path, expected):
    assert sha256(path.read_bytes()).hexdigest() == expected, path
    return run_path(str(path))


def verify(args):
    rounds = args.benchmarks / "round-entry"
    folder = rounds / "short-press"
    prior = pinned(folder / "prior.py", "2b7c1ef6b04d431a55cc7eaf9e66cae60ad02aa2d9cbac8097a8a0c3d4600a32")
    grader = pinned(rounds / "round-clauses/blind.py", "dca3c5125371c24fc56aeda7fb39b1e1c9b01fa547205411577ed583004614de")
    load = grader["pinned"]
    lock = load(folder / "freeze.json", "54019f349505905900177ee1c53d5236f39ce0e31d677b9bd0c809b420f605b6")
    outcome = load(folder / "outcome.json", "3eb42da1f753d0ced1c3eb88d005861abe891093e5b561f805f75c3e4b1b8e46")
    summary = load(folder / "summary.json", outcome["summary"])
    plan = load(folder / "registration.json", summary["registration"])
    args.root = folder
    evaluate = grader["evaluate"]
    evaluate.__globals__.update(HEADS=lock["heads"], MIXED=lock["deck"])
    panel = evaluate(args)
    assert all(row["matched"] for row in panel["results"])

    from agent import Agent
    step = pinned(rounds / "single-opening/opening.py", grader["OPENING"])["step"]
    inspect = pinned(rounds / "named-controls/language.py", grader["LANGUAGE"])["inspect"]
    case = plan["games"]["twhols"]
    recorded = case["registry"]["controls"]
    arm = summary["games"]["twhols"]["live"]["candidate"]
    wire, packet = prior["first"](args.benchmarks, folder, "twhols", arm, recorded)
    opening = inspect(step, packet, recorded)
    assert opening == inspect(step, packet, case["usual_controls"])
    assert opening["action"] == ["press_key", {"key": "Space", "hold_ms": 100}]
    assert opening["policy"] == "retry"
    raw, tools = packet
    assert step(Agent(), packet, recorded, frames=raw["frames"][1:]) == ["skip", {}]
    assert step(Agent(), (raw, [t for t in tools if t.name != "press_key"]), recorded) == ["skip", {}]

    results = []
    for key in ("Space", "Enter", "X", "7"):
        for legend in ("[Tap] Turn", f"Tap {key} to turn."):
            def controls(line):
                return f"{key} is the only button. " + line.format(key=key, other="Z") + "\n" + legend

            retry = controls("Press {key} to start or retry.")
            first = controls("Press {key} to start.")
            direct = inspect(step, packet, retry)
            assert direct["policy"] == "retry" and inspect(step, packet, first)["policy"] == "first"
            for phrase in POSITIVE:
                result = inspect(step, packet, controls(phrase))
                assert result == direct, (key, phrase, result)
            for phrase in NEGATIVE:
                result = inspect(step, packet, controls(phrase))
                assert result == {"action": ["skip", {}], "policy": None}, (key, phrase, result)
            gated = 0
            for objective in ("The game starts automatically.", "The round begins on its own.",
                              "Start on the signal.", "Score points without input."):
                for text in (first, retry, controls(POSITIVE[0])):
                    info = dict(raw["info"], controls=text, description=objective)
                    assert step(Agent(), packet, text, info=info) == ["skip", {}]
                    gated += 1
            results.append(dict(key=key, legend=legend, positive=len(POSITIVE), negative=len(NEGATIVE),
                                objectives=gated, reference=direct))
    return dict(panel=panel, twhols=dict(wire=wire, opening=opening), incomplete=2, checks=results)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "kit", "build"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    cli.add_argument("pin")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    print(json.dumps(verify(cli.parse_args()), indent=2, allow_nan=False))
