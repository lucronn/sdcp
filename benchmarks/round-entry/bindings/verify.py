"""Evaluate the eleventh revision on the published camera evidence."""
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
EARLIER = HERE.parent
REMATCH = "8bec814397ce1b25c9488f3936ada683ae8089105e59d7e8014d20957f644950"
NEW = "9c85cba60c593ab2f36c1416b460696b288f71fec360bb81220ae55ff2ee5eb4"


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def qualify(build):
    tests = run_path(str(EARLIER / "qualification.py"))
    checks = tests["checks"](HERE, build)
    extra = {"handoff": 8, "prompt": 7, "grid": 8, "language": 10,
             "conditions": 10, "sign": 8, "lanes": 4, "play": 8,
             "gestures": 5, "letters": 5, "intent": 10, "preview": 8, "first_play": 3,
             "confidence": 5, "launch": 8, "drop": 4, "shot": 4,
             "board_scope": 6, "mouse": 5, "runner": 5, "poststart": 9,
             "caption": 5, "penalty": 4, "legend": 4, "hints": 7,
             "visible-jump": 7, "visible-disc": 6, "visible-drop": 8,
             "recovery-group": 8, "recovery-delivery": 8, "recovery-border": 10, "recovery-track": 6,
             "bindings-direction": 8, "bindings-discs": 10, "bindings-aim": 8, "bindings-columns": 12}
    for key, number in extra.items():
        case = read(HERE / (key + "-tests.json"))
        assert case["passed"] and case["tests"] == number
        assert case["modules"] and all(build["files"][k] == pin for k, pin in case["modules"].items())
    before = read(EARLIER / "recovery/trial-audit.json")
    after = read(HERE / "trial-audit.json")
    for name, case in before["cases"].items():
        newer = after["cases"][name]
        for key, result in case["results"].items():
            if result["matched"]:
                assert newer["results"][key]["matched"]
    with TemporaryDirectory() as temp:
        root = Path(temp)
        (root / "reference-audit.json").symlink_to(EARLIER / "reference-audit.json")
        (root / "trial-audit.json").symlink_to(HERE / "trial-audit.json")
        comparison = tests["replays"](root, build)
    assert comparison["passed"] and comparison["current"] >= 78
    return dict(checks, additional=sum(extra.values()), matches=comparison["current"],
                max_ms=after["max_ms"])


def earlier_starts(build, plan, check):
    series = (("first", "."), ("second", "followup"), ("third", "transfer"),
              ("fourth", "meaning"), ("fifth", "confidence"), ("sixth", "scope"),
              ("seventh", "roles"), ("eighth", "readout"), ("ninth", "visible"), ("tenth", "recovery"))
    assert plan["books"]["trial"] == build["notebook"]
    baseline = EARLIER / "recovery"
    totals = dict(previous=0, retained=0, correct=0, adverse_inputs=0)
    for name, folder in series:
        current = HERE / (name + ".json")
        prior = baseline / ("trial-openings.json" if name == "tenth" else current.name)
        with TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "openings.py").symlink_to(EARLIER / "openings.py")
            (root / "prompts").symlink_to(EARLIER / folder / "prompts")
            (root / "trial-openings.json").symlink_to(current)
            (root / "reference-openings.json").symlink_to(prior)
            checks = check(root, plan, "trial")
            check(root, plan, "reference")
        totals["correct"] += checks["correct"]
        totals["adverse_inputs"] += checks["adverse_inputs"]
        old, new = (read(path)["games"] for path in (prior, current))
        for family, rows in old.items():
            assert new[family]["requests"] == rows["requests"]
            for case, result in zip(rows["positive"], new[family]["positive"], strict=True):
                assert case["expected"] == result["expected"]
                if case["matched"]:
                    totals["previous"] += 1
                    totals["retained"] += int(result["matched"])
    assert totals["previous"] == totals["retained"] == 223
    assert totals["adverse_inputs"] == 0
    return totals


def check_series(folder, pin, build, compare):
    path = HERE / folder
    plan = read(path / "registration.json")
    assert digest(path / "registration.json") == pin
    assert plan["books"]["trial"] == build["notebook"]
    assert plan["series"]["build"] == digest(HERE / "build.json")
    prior = EARLIER / "recovery/fresh"
    original = read(prior / "registration.json")
    assert plan["books"]["reference"] == original["books"]["trial"]
    assert plan["books"]["ranked"] == original["books"]["ranked"]
    assert plan["grid"] == 4 and plan["fps"] == 20 and plan["max_relay_ms"] == 200
    assert plan["sdk"] == original["sdk"] and plan["readers"] == original["readers"]
    if folder == "rematch":
        assert plan["cases"] == original["cases"] and plan["controls"] == original["controls"]
        source = read(prior / "results.json")["games"]
        for name, item in read(path / "results.json")["games"].items():
            assert item["players"]["reference"] == source[name]["players"]["trial"]
            assert item["players"]["ranked"] == source[name]["players"]["ranked"]
    for name, case in plan["cases"].items():
        assert case["seconds"] == 30
        games = HERE if folder == "fresh" else EARLIER / "recovery"
        for ext, tag in ((".html", "html"), (".json", "manifest")):
            assert digest(games / "independent/games" / (name + ext)) == case[tag]

    # Reuse the published judge for all counts, ties, timing and request digests.
    # The same first-turn replies are checked against the identical notebook pins in both series.
    with TemporaryDirectory() as temp:
        root = Path(temp)
        (root / "openings.py").symlink_to(EARLIER / "openings.py")
        (root / "prompts").symlink_to(HERE / "prompts")
        (root / "fresh").symlink_to(path)
        for role in plan["books"]:
            file = role + "-openings.json"
            (root / file).symlink_to(HERE / file)
        result = compare(root, pin)
    games = len(result["players"]["trial"]["scored"])
    pair = result["versus"]["reference"]
    if folder == "rematch":
        passed = games == 6 and not pair["lost"]
    else:
        passed = games >= 4 and len(pair["won"]) >= 1 and not pair["lost"]
    return dict(registration=pin, players=result["players"], versus=result["versus"], passed=passed), result["openings"]


def evaluate():
    build = read(HERE / "build.json")
    assert build["previous"] == read(EARLIER / "recovery/build.json")["notebook"]
    assert build["notebook"] == "d2b8e8d1f211766087f0c1a4f4cbd31c0a3e0370b311ff53affaa59d31b44cb2"
    assert build["patches"]["bindings.patch"] == digest(HERE / "bindings.patch")
    summary = run_path(str(EARLIER / "summary.py"))
    plan = read(HERE / "fresh/registration.json")
    familiar, original_openings = check_series("rematch", REMATCH, build, summary["compare"])
    fresh, openings = check_series("fresh", NEW, build, summary["compare"])
    assert original_openings == openings
    return dict(notebook=build["notebook"], qualification=qualify(build),
                previous_starts=earlier_starts(build, plan, summary["first_turns"]),
                rematch=familiar, openings=openings, independent=fresh,
                passed=familiar["passed"] and fresh["passed"])


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    print(json.dumps(evaluate(), indent=2))
