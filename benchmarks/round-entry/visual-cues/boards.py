"""Grade two-example counting through the installed player on the recorded organizer clock."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from itertools import combinations
import json
from pathlib import Path
from random import Random
from runpy import run_path
import sys


FIXTURES = "d0c2f8f70d127a9a8d4216b25bd0f91b6c07070302a8ffb97c7133aaafe93e3d"
EARLIER = "a1460944a7a1129f776b36e59cb08d2ba901f45e3ed7b809205dc9c51b915903"
CONTROLS = ("duplicate reference", "duplicate reference", "covered counter", "missing counter")


def boards(seed, fixtures):
    """For each answer, draw four pairs of shapes and test each order in a new layout."""
    order = Random(f"{seed}:combined:order")
    symbols = list(fixtures.ICONS)
    pairs = list(combinations(symbols, 2))
    order.shuffle(pairs)
    cells = [(x, y) for x in range(10, 88, 16) for y in range(28, 88, 15)]
    layouts = []
    for answer in range(2, 6):
        controls = list(CONTROLS)
        order.shuffle(controls)
        for group, defect in enumerate(controls):
            pair = pairs[((answer - 2) * len(controls) + group) % len(pairs)]
            first = order.randint(1, answer - 1)
            matches = [pair[0]] * first + [pair[1]] * (answer - first)
            distractors = [icon for icon in symbols if icon not in pair]
            for left, right in (pair, pair[::-1]):
                index = len(layouts)
                rng = Random(f"{seed}:combined:{index}")
                items = matches + rng.choices(distractors, k=rng.randint(1, 4))
                rng.shuffle(items)
                points = rng.sample(cells, len(items))
                board = [(icon, x + rng.randint(-3, 3), y + rng.randint(-2, 2))
                         for icon, (x, y) in zip(items, points, strict=True)]
                assert left != right and left in items and right in items
                assert sum(icon in pair for icon in items) == answer < len(items)
                layouts.append(dict(index=index, target=left, other=right, items=board,
                                    answer=answer, defect=defect, color=rng.choice(list(fixtures.COLORS)),
                                    quality=rng.randint(74, 94), offset=[rng.randint(0, 6), rng.randint(0, 5)],
                                    reference_spacing=rng.randint(7, 9), spacing=rng.randint(18, 25),
                                    onset=rng.randint(52, 104), interval=rng.randint(24, 42)))
    order.shuffle(layouts)
    return layouts


def evaluate(fixtures, history, opening, layout, defect=None):
    """Put the extra symbol in the header via the existing renderer's symbol list."""
    second = layout["target"] if defect == "duplicate reference" else layout["other"]
    sx, sy = layout["offset"]
    header = (second, 53 + sx + layout["reference_spacing"], 9 + sy)
    scene = dict(layout, items=[header, *layout["items"]])
    mask = defect if defect in ("covered counter", "missing counter") else None
    result = fixtures.evaluate(scene, mask, history, opening)
    if defect:
        result["eligible_requests"] = 0
        result["outcome"] = "withheld" if result["request"] is None else "false_answer"
        return result

    # Require two pictures before requesting the tap and enough time for it to land.
    start = layout["onset"] + (layout["answer"] - 1) * layout["interval"]
    stop = start + layout["interval"]
    choices = [frame for frame in range(12, stop - fixtures.DELIVERY_FRAMES, 4) if frame > start]
    assert len(choices) >= 4
    result["eligible_requests"] = len(choices)
    if result["outcome"] == "correct" and result["request"] not in choices:
        result["outcome"] = "wrong"
    return result


def outcomes(results):
    counts = Counter(result["outcome"] for result in results)
    return {label: counts[label] for label in ("correct", "wrong", "abstained")}


def prior_questions(fixtures, history, opening, report):
    """Keep all six original pictures and extend the clock for the answer of six."""
    fixtures.DIGITS += ((14, 16, 30, 17, 14),)
    trials = []
    for trial in report["trials"]:
        layout = trial["layout"]
        if layout["defect"] != "two examples":
            continue
        pair = {layout["target"], layout["other"]}
        answer = sum(icon in pair for icon, _, _ in layout["items"])
        assert len(pair) == 2 and answer == len(layout["items"]) <= 6
        combined = dict(layout, answer=answer, reference_spacing=8, defect=None)
        result = evaluate(fixtures, history, opening, combined)
        assert result["jpegs"][:-1] == trial["control"]["jpegs"]
        trials.append(dict(index=layout["index"], answer=answer, result=result))
    assert len(trials) == 8
    return dict(report=EARLIER, seed=report["seed"], original_digits=[0, 1, 2, 3, 4, 5],
                added_digit=6, extra_intervals=1, totals=outcomes(t["result"] for t in trials), trials=trials)


def check(args):
    rounds = args.benchmarks / "round-entry"
    library = run_path(str(rounds / "first-round/replay.py"))
    folder = rounds / "still-questions"
    report = library["pinned"](folder / "puzzles-candidate.json", EARLIER)
    path = folder / "puzzles.py"
    assert library["digest"](path) == report["generator"] == FIXTURES
    spec = spec_from_file_location("counting_fixtures", path)
    fixtures = module_from_spec(spec)
    spec.loader.exec_module(fixtures)
    opening = library["opening"]
    identity = opening["installed"](args)
    history, requests = fixtures.camera(args, library)
    assert requests == report["original_requests"]

    trials = []
    deck = sha256()
    for layout in boards(args.seed, fixtures):
        valid = evaluate(fixtures, history, opening, layout)
        control = evaluate(fixtures, history, opening, layout, layout["defect"])
        assert valid["jpegs"] != control["jpegs"]
        inputs = [layout, valid["jpegs"], control["jpegs"]]
        deck.update(json.dumps(inputs, sort_keys=True, separators=(",", ":")).encode())
        trials.append(dict(layout=layout, valid=valid, control=control))
    assert len({t["valid"]["jpegs"][0] for t in trials}) == 32
    totals = outcomes(t["valid"] for t in trials)
    totals["false_answers"] = sum(t["control"]["outcome"] == "false_answer" for t in trials)
    totals["withheld"] = sum(t["control"]["outcome"] == "withheld" for t in trials)
    assert sum(totals.values()) == 64
    passed = totals["correct"] >= 28 and totals["false_answers"] == 0
    prior = prior_questions(fixtures, history, opening, report)
    return dict(notebook=identity["notebook"], seed=args.seed, generator=library["digest"](Path(__file__)),
                fixtures=FIXTURES, capture=fixtures.CAPTURE, original_requests=requests, deck=deck.hexdigest(),
                totals=totals, target_met=passed, trials=trials, prior=prior)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("benchmarks", "kit", "build"):
        cli.add_argument(key, type=lambda path: Path(path).resolve())
    cli.add_argument("pin")
    cli.add_argument("seed", type=int)
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode and args.seed > 0):
        cli.error("Use python -I -B with assertions enabled and a positive seed")
    print(json.dumps(check(args), indent=2, allow_nan=False))
