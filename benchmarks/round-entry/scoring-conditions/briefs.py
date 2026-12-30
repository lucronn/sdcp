"""Change only the objective on a recorded opening packet and check the actual first move."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


OPENING = "7372b00ae6acaba8521d1a800c6ee35bbe656c6231c570d514801369c67468cc"
REFERENCE = "1d37273c6e29ff352b96f56b6ea4b37d6605a95f581be5497240e3cc8bb145ef"
HEADINGS = {
    "first": "Tap Space to begin your first attempt.",
    "retry": "Press Space to start or retry after game over.",
}
LEGENDS = ("[Tap] Turn", "[Hold] Walk", "[Hold] Bend\n[Release] Jump")
PLAY = (
    "Get the highest score you can.",
    "Score as many points as possible before time runs out.",
    "Score as many points as possible in 60 seconds. You may play again after game over.",
    "Collect stars while avoiding spikes.",
    "Earn points when you catch a star.",
    "Survive for 60 seconds.",
    "Collect the key to unlock the door.",
    "Do not hit walls.",
    "You get a bonus if you clear the board.",
    "Stay alive until the timer expires.",
    "Avoid touching the spikes while collecting the gems.",
    "Extra points are awarded after every stage.",
)
BLOCK = (
    "The game starts automatically.",
    "Start on the signal.",
    "Wait for the green flag before playing.",
    "You must not start yet.",
    "Press Enter to begin.",
    "Use the mouse to open the menu.",
    "Hold the key for two seconds.",
    "Only start when the light turns green.",
    "You cannot use Space to play.",
    "No input is allowed.",
    "The first round begins on its own.",
    "A second button is required.",
)


def development():
    rows = [dict(description=goal, launch=True) for goal in PLAY]
    for restriction in BLOCK:
        for goal in (restriction, PLAY[1] + " " + restriction, restriction + " " + PLAY[3]):
            rows.append(dict(description=goal, launch=False))
    return [dict(id=i, **row) for i, row in enumerate(rows, 1)]


def inspect(step, request, controls, description, **changes):
    from agent import Agent

    packet, _ = request
    player = Agent()
    info = dict(packet["info"], description=description, controls=controls)
    tool, params = step(player, request, controls, info=info, **changes)
    if tool == "press_key":
        params = dict(params, hold_ms=params.get("hold_ms", 100))
    first = player.unfamiliar.first_round
    timing = getattr(player.unfamiliar, "timing", None)
    policy = "first" if first else "retry" if timing else None
    return dict(action=[tool, params], policy=policy)


def evaluate(args):
    rounds = args.benchmarks / "round-entry"
    source = rounds / "single-opening/opening.py"
    assert sha256(source.read_bytes()).hexdigest() == OPENING
    opening = run_path(str(source))
    opening["installed"](args)
    tracks, camera = opening["cameras"](args.benchmarks)
    reference = opening["pinned"](rounds / "monochrome/words.json", REFERENCE)
    assert camera == reference["camera"]
    packet, tools = request = tracks["once"][0]
    step = opening["step"]
    if args.evidence:
        lock = json.loads((args.evidence / "freeze.json").read_bytes())
        assert args.pin in lock["players"].values()
        assert lock["scripts"]["briefs.py"] == sha256(Path(__file__).read_bytes()).hexdigest()
        data = (args.evidence / "objectives.json").read_bytes()
        assert sha256(data).hexdigest() == lock["objectives"]
        rows = json.loads(data)
        assert len(rows) == 48 and sum(row["launch"] for row in rows) == 24
    else:
        rows = development()
    assert [r["id"] for r in rows] == list(range(1, len(rows) + 1))
    assert all(type(r["launch"]) is bool and r["description"].strip() for r in rows)
    assert len({r["description"] for r in rows}) == len(rows)
    idle = dict(action=["skip", {}], policy=None)
    forms = []
    for policy, heading in HEADINGS.items():
        for legend in LEGENDS:
            controls = opening["controls"](heading, legend)
            expected = dict(action=["press_key", dict(key="Space", hold_ms=100)], policy=policy)
            actual = inspect(step, request, controls, packet["info"]["description"])
            assert actual == expected, (controls, actual)
            forms.append(dict(controls=controls, expected=expected))

    results = []
    false_retries = 0
    for row in rows:
        failures = []
        for i, form in enumerate(forms):
            actual = inspect(step, request, form["controls"], row["description"])
            expected = form["expected"] if row["launch"] else idle
            if actual != expected:
                failures.append(dict(form=i, **actual))
            false_retries += int(expected["policy"] != "retry" and actual["policy"] == "retry")
        results.append(dict(**row, passed=not failures, failures=failures))
    incomplete = []
    for i, form in enumerate(forms):
        without_key = [tool for tool in tools if tool.name != "press_key"]
        for name, catalog, changes in (
            ("frames", tools, dict(frames=packet["frames"][1:])),
            ("tool", without_key, {}),
            ("held", tools, dict(held=dict(packet["held"], keys=["Space"]))),
            ("busy", tools, dict(program_left_s=.4)),
        ):
            actual = inspect(step, (packet, catalog), form["controls"], PLAY[1], **changes)
            assert actual["action"] == idle["action"], (i, name, actual)
            incomplete.append([i, name])
    return dict(player=args.pin, camera=camera, forms=forms, results=results,
                positive=sum(r["passed"] and r["launch"] for r in results),
                negative=sum(r["passed"] and not r["launch"] for r in results),
                false_retries=false_retries, incomplete=incomplete)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__, allow_abbrev=False)
    for key in ("benchmarks", "kit", "build"):
        cli.add_argument(key, type=lambda path: Path(path).resolve())
    cli.add_argument("pin")
    cli.add_argument("--evidence", type=lambda path: Path(path).resolve())
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run with -I -B and assertions enabled")
    print(json.dumps(evaluate(cli.parse_args()), indent=2, allow_nan=False))
