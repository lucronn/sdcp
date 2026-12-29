"""Compare the same players and games when a human shortens the instructions."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


ORIGINAL = "526886be8099070059c64e15de696cc0ca9d63849408bd8a58461af7740ddf53"
SHORT = {
    "iris": ("Hold ArrowUp or ArrowDown to move the left paddle.", "Return the ball."),
    "ochre": ("Left-click the moving yellow pearl. Avoid red mines.", "Hit the yellow pearl."),
    "pearl": ("Hold ArrowLeft or ArrowRight to move the paddle.", "Return the ball."),
    "plum": ("Left-click the moving green lantern. Avoid red lanterns.", "Hit the green lantern."),
}


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def prepare(folder, original):
    for name, (controls, goal) in SHORT.items():
        path = folder / "games" / (name + ".json")
        case = original["cases"][name]
        assert digest(path) == case["manifest"]
        assert digest(path.with_suffix(".html")) == case["html"]
        brief = read(path)
        brief.update(controls=controls, description=goal)
        path.write_text(json.dumps(brief, ensure_ascii=False, indent=2) + "\n")


def compare(folder, baseline, plan, benchmarks, kit):
    driver = run_path(str(folder / "grade.py"))
    tools = driver["readers"](benchmarks, kit)
    edited = read(folder / "registration.json")
    assert edited["cases"].keys() == plan["cases"].keys() == SHORT.keys()
    for key in plan.keys() - {"cases", "controls"}:
        assert plan[key] == edited[key], key
    original = read(baseline / "results.json")
    shorter = read(folder / "results.json")
    pin = digest(folder / "registration.json")
    assert original["registration"] == ORIGINAL and shorter["registration"] == pin
    report = {}
    for name, case in plan["cases"].items():
        revised = edited["cases"][name]
        controls, goal = SHORT[name]
        fields = dict(case["registry"], controls=controls, description=goal)
        assert revised == dict(case, registry=fields, manifest=digest(folder / "games" / (name + ".json")))
        assert digest(folder / "games" / (name + ".html")) == case["html"]
        report[name] = {}
        for role in ("parent", "trial"):
            runs = []
            for root, spec, grades in ((baseline, case, original), (folder, revised, shorter)):
                pair = root / "pairs" / f"{name}-{role}"
                card, pictures, moves = driver["measure"](
                    pair, spec, plan["books"][role], plan["agents"][role]["agent.py"], tools)
                assert card == grades["games"][name]["players"][role]
                runs.append((card, pictures, moves))
            (before, first, a), (after, second, b) = runs
            assert before["browser"] == after["browser"]
            delta = next((4*i for i, (x, y) in enumerate(zip(a, b, strict=True), 1) if x != y), None)
            count = delta or len(first)
            assert first[:count] == second[:count]
            report[name][role] = dict(original=before["score"], shortened=after["score"],
                                      original_inputs=before["active"], shortened_inputs=after["active"],
                                      first_difference=delta, matching_prefix=count,
                                      same_actions=sum(x == y for x, y in zip(a, b, strict=True)))
    return dict(original=ORIGINAL, shortened=pin, comparison=report)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("prepare", "compare"))
    for arg in ("original", "shortened", "benchmarks", "kit"):
        parser.add_argument(arg, type=lambda value: Path(value).resolve())
    options = parser.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Use python -I -B with assertions enabled")
    source = options.original / "registration.json"
    assert digest(source) == ORIGINAL
    plan = read(source)
    if options.mode == "prepare":
        prepare(options.shortened, plan)
    else:
        data = compare(options.shortened, options.original, plan, options.benchmarks, options.kit)
        print(json.dumps(data, indent=2))
