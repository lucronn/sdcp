"""Compare gameplay plans and physical actions on the original TEETER opening request."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


R46 = "f3adbbfa91a902505b2d66a3630846a2a656e35c928b2cdcefae46396b3910e8"
OPENING = "7372b00ae6acaba8521d1a800c6ee35bbe656c6231c570d514801369c67468cc"
# One-based eligible line numbers, in author order, supported in all three labelled games.
DECKS = (
    ("control-reader/cases.json", "aa949c8f37eeba86b99710040b5d4fefe028b0bb772f053a39e410d9e6f2708a",
     "retry", set(range(1, 25)) - {19, 23}),
    ("round-instructions/deck.json", "dae69a9e7494ab1d257b8582ec87d9e34881522eeb0c8a2452ddc991c9bd6c96",
     "retry", set(range(1, 17))),
    ("round-roles/deck.json", "40e3589470981ea355c278955a0e3fac760acf414d34ec6178112e68743e917f",
     "retry", {4, 7, 9, 10}),
    ("single-opening/deck.json", "beaf1d1376ca89213ab278639593a0136c11fd0eb1c061c3c102835ad50b7444",
     "first", {1, 3, 5, 9, 10, 11, 12, 13, 15, 16}),
)
WRITTEN = ("Tap Space to jump. Hold Space to fly.", "Hold Space to walk.", "Tap Space to turn.")


def inspect(step, request, text):
    from agent import Agent

    player = Agent()
    tool, params = step(player, request, text)
    if tool == "press_key":
        params = dict(params, hold_ms=params.get("hold_ms", 100))
    first = player.unfamiliar.first_round
    timing = first or getattr(player.unfamiliar, "timing", None)
    result = dict(action=[tool, params], policy=None)
    if timing:
        result.update(policy="first" if first else "retry", key=timing.key, paired=timing.paired,
                      launch=timing.launch, press=timing.press, plans=timing.plans,
                      rhythm=first.rhythm if first else None, jump=timing.lift is not None,
                      shooting=timing.shooting, study_taps=timing.study_taps)
    return result


def focused(run, previous):
    pairs = []
    for key, heading, labelled, named, policy, declare in (
        ("Space", "Tap Space to start the first round.", "[Tap] Jump", "Tap Space to jump.", "first", False),
        ("X", "Press X to start or retry.", "[Hold] Walk", "Hold X to walk.", "retry", False),
        ("Enter", "Tap Enter to start the first round.", "[Tap] Turn", "Tap Enter to turn.", "first", True),
        ("7", "Press 7 to start or retry.", "[Hold] Walk", "Hold 7 to walk.", "retry", True),
    ):
        prefix = f"{key} is the only button. "
        reference = run(prefix + heading + "\n" + labelled)
        text = (prefix if declare else "") + heading + " " + named
        actual = run(text)
        assert reference["policy"] == policy
        assert reference["action"] == ["press_key", {"key": "x" if key == "X" else key, "hold_ms": 100}]
        if not previous:
            assert actual == reference, (text, actual, reference)
        pairs.append(dict(text=text, matches=actual == reference, labelled=reference, written=actual))
    rejected = []
    for text in (
        "Tap Space to start the first round. Tap Z to jump.",
        "Use only X. Tap X to start the first round. Hold Enter to walk.",
        "Press Space to start or retry. Press Space to open the map. Hold Space to walk.",
        "Press X to start or retry. Tap X to turn. Press Enter to pause.",
        "Tap Space to start the first round. Tap Space to jump only after the signal.",
        "Space is the only button. Tap Space to start the first round. Tap Space to jump. Tap Space to jump.",
        "Only key: X. Press X to start or retry. Hold X to set the angle. Release Z to fire.",
    ):
        result = run(text)
        if not previous:
            assert result["policy"] is None, (text, result)
        rejected.append(dict(text=text, **result))
    return dict(pairs=pairs, conflicts=rejected)


def audit(args):
    rounds = args.benchmarks / "round-entry"
    path = rounds / "single-opening/opening.py"
    assert sha256(path.read_bytes()).hexdigest() == OPENING
    opening = run_path(str(path))
    opening["installed"](args)
    tracks, camera = opening["cameras"](args.benchmarks)
    request = tracks["once"][0]

    def run(text):
        return inspect(opening["step"], request, text)

    language = opening["language"]
    forms = dict(labelled=language["LEGENDS"], written=WRITTEN)
    expected = {}
    for policy, heading in (("retry", language["ORIGINAL"]), ("first", "Tap Space to start the first round.")):
        expected[policy] = [run(opening["controls"](heading, legend)) for legend in forms["labelled"]]
        for plan in expected[policy]:
            assert plan["policy"] == policy and plan["action"] == ["press_key", {"key": "Space", "hold_ms": 100}]
    previous = args.pin == R46
    decks = {}
    totals = {key: dict(eligible=0, labelled=0, written=0, adverse=0, false_labelled=0, false_written=0)
              for key in expected}
    for source, pin, policy, retained in DECKS:
        authors = opening["pinned"](rounds / source, pin)
        valid = [text for group in authors for text in group["eligible"]]
        adverse = [text for group in authors for text in group["adverse"]]
        count = totals[policy]
        count["eligible"] += len(valid)
        count["adverse"] += len(adverse)
        deck = dict(source=pin, policy=policy)
        for form, legends in forms.items():
            def observe(line):
                return [run(opening["controls"](line, legend)) for legend in legends]

            supported = [i for i, line in enumerate(valid, 1) if observe(line) == expected[policy]]
            # A retry near miss may still contain an authorized first-round launch.
            # A single-start near miss may activate neither policy.
            false = []
            for i, line in enumerate(adverse, 1):
                replies = observe(line)
                if any(r["policy"] == "retry" or (policy == "first" and r["policy"]) for r in replies):
                    false.append(dict(index=i, text=line, policies=[r["policy"] for r in replies]))
            if previous and form == "labelled":
                assert set(supported) == retained, source
            if not previous:
                assert retained <= set(supported), (source, form, sorted(retained - set(supported)))
                assert not false, (source, form, false)
            count[form] += len(supported)
            count["false_" + form] += len(false)
            deck[form] = dict(supported=supported, false_activations=false)
        decks[source] = deck
    assert totals["retry"]["eligible"] == totals["retry"]["adverse"] == 56
    assert totals["first"]["eligible"] == totals["first"]["adverse"] == 16
    if previous:
        assert (totals["retry"]["written"], totals["first"]["written"]) == (2, 0)
        assert totals["retry"]["false_written"] == 1 and totals["first"]["false_written"] == 0
    return dict(notebook=args.pin, camera=camera, forms=forms, expected=expected, totals=totals,
                decks=decks, focused=focused(run, previous))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "kit", "build"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    cli.add_argument("pin")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    print(json.dumps(audit(cli.parse_args()), indent=2, allow_nan=False))
