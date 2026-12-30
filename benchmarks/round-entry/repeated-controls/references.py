"""Check local gesture references at the installed Agent.step boundary."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


def verify(args):
    folder = args.benchmarks / "round-entry"
    grader = run_path(str(folder / "round-clauses/blind.py"))
    opening = folder / "single-opening/opening.py"
    language = folder / "named-controls/language.py"
    assert sha256(opening.read_bytes()).hexdigest() == grader["OPENING"]
    assert sha256(language.read_bytes()).hexdigest() == grader["LANGUAGE"]
    reader = run_path(str(opening))
    reader["installed"](args)
    from agent import Agent

    inspect = run_path(str(language))["inspect"]
    tracks, camera = reader["cameras"](args.benchmarks)
    step = reader["step"]
    packet, tools = first = tracks["once"][0]
    example = "Tap {key} to start. After a loss, one more starts your next run."
    responses = {}
    for key in ("X", "Enter", "7", "Space"):
        header = f"{key} is the only button. "
        reference = header + f"Press {key} to start or retry.\n[Tap] Turn"
        direct = inspect(step, first, reference)
        assert direct["policy"] == "retry"
        expected = {"key": key.lower() if key == "X" else key, "hold_ms": 100}
        assert direct["action"] == ["press_key", expected]
        for legend in ("[Tap] Turn", f"Tap {key} to turn."):
            text = header + example.format(key=key) + "\n" + legend
            assert inspect(step, first, text) == direct, text
        responses[key] = direct

    invalid = {}
    for line in (
        "One more starts your next run.",
        "Use the same button to start. Lost? Tap it again.",
        "Tap Enter to start. Lost? One more starts the game.",
        "Tap Space to start. After a loss, press Enter to play again.",
        "Tap Space twice to start. Lost? Do it again.",
        "When the bell rings, tap Space to start. Lost? One more starts a new round.",
        "Tap Space to start. Lost? Tap it again to open the menu.",
        "Tap Space to start. Lost? Double tap for a rematch.",
        "Never tap Space to start. When you lose, do the same.",
    ):
        text = reader["controls"](line, "[Tap] Turn")
        reply = inspect(step, first, text)
        assert reply == {"action": ["skip", {}], "policy": None}, (line, reply)
        invalid[line] = reply["action"]

    valid = reader["controls"](example.format(key="Space"), "[Tap] Turn")
    invalid["missing press tool"] = step(Agent(), (packet, [t for t in tools if t.name != "press_key"]), valid)
    invalid["missing opening frame"] = step(Agent(), first, valid, frames=packet["frames"][1:])
    goal = dict(packet["info"], controls=valid, description="Only play on a green light.")
    invalid["restricted objective"] = step(Agent(), first, valid, info=goal)
    player = Agent()
    assert step(player, first, valid)[0] == "press_key"
    invalid["missing receipt"] = step(player, tracks["once"][1], valid, last_action={})
    assert all(reply == ["skip", {}] for reply in invalid.values()), invalid
    return dict(notebook=args.pin, camera=camera, actions=responses, rejected=invalid)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("benchmarks", "kit", "build"):
        cli.add_argument(name, type=Path)
    cli.add_argument("pin")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    print(json.dumps(verify(cli.parse_args()), indent=2, allow_nan=False))
