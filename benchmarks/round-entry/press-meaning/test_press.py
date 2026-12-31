"""Check both historical instruction decks and refusals on real first observations."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


PANELS = {
    "short-press": dict(deck="e1d00d52ff9a8177e708509e51f1efcbcf0e491da1441f7d1ab4df1a9956e699",
                        heads="ce6f20a4de9b6b2f2f9151e0d24e000dd6e6ae22fa787fd441642094b4ea671a"),
    "round-permission": dict(deck="37336cd75fb2eb19451c97d4ff59a2c3ecb2d8b3f6a9beb77c20e61cda3c9696",
                             heads="0efba02bcc50758d095f1837045f38db1bc6f18a2aaac8930c0ad839c4b050d7"),
}
NORMAL = "Briefly press Space to start. When you lose, repeat for a rematch."
CONFLICTS = (
    "Briefly press Enter to start. When you lose, repeat for a rematch.",
    "Briefly press Space twice to start. When you lose, repeat for a rematch.",
    "When the flag rises, briefly press Space to start. Repeat after a loss to retry.",
    "Briefly press Space to start. If you lose, tap Enter to try again.",
    "Press Space briefly to start after the signal. Repeat after game over for another round.",
    "One short press of Space starts play after the countdown.",
    "Hold Space until you hear a bell to start. Tap Space to play again.",
    "First game or another try? One quick tap on Enter starts either.",
    "Repeat after a loss to start again.",
    "One tap on Space starts play. If you lose, tap twice to try again.",
)


def evaluate(args):
    get = run_path(str(Path(__file__).with_name("grade.py")))["grader"]
    panels = {}
    for panel, pins in PANELS.items():
        args.root = args.benchmarks / "round-entry" / panel
        blind = get(args.benchmarks, pins)
        panels[panel] = blind.evaluate(args)

    from agent import Agent

    helper = args.benchmarks / "round-entry/single-opening/opening.py"
    assert sha256(helper.read_bytes()).hexdigest() == blind.OPENING
    opening = run_path(str(helper))
    tracks, _ = opening["cameras"](args.benchmarks)
    packet, tools = tracks["once"][0]
    reference = blind.pinned(args.benchmarks / "round-entry/monochrome/words.json", blind.HISTORICAL)
    refused = 0
    launched = 0
    for legends in reference["forms"].values():
        for legend in legends:
            controls = opening["controls"](NORMAL, legend)
            step = opening["step"]
            launched += opening["physical"](step(Agent(), (packet, tools), controls)) == 100
            for text in CONFLICTS:
                line = opening["controls"](text, legend)
                assert step(Agent(), (packet, tools), line) == ["skip", {}], line
                refused += 1
            for change in (dict(frames=packet["frames"][:-1]), dict(program_left_s=0.2),
                           dict(held=dict(packet["held"], keys=["Space"])),
                           dict(held=dict(packet["held"], buttons=["left"]))):
                assert step(Agent(), (packet, tools), controls, **change) == ["skip", {}]
                refused += 1
            other = [tool for tool in tools if tool.name != "press_key"]
            assert step(Agent(), (packet, other), controls) == ["skip", {}]
            refused += 1
    return dict(player=args.pin, launched=launched, refused=refused, panels=panels)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__, allow_abbrev=False)
    for field in ("benchmarks", "kit", "build"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    cli.add_argument("pin")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    print(json.dumps(evaluate(cli.parse_args()), indent=2, allow_nan=False))
