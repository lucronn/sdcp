"""Evaluate the eighteenth revision on the published camera evidence."""
from hashlib import sha256
import json
import tarfile
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
EARLIER = HERE.parent
REMATCH = "f1c7d7f23c53704fa6002d38e292049c36867bb170ba8046e67d628e0bf92d07"
NEW = "ae96e9cb235b920d0b2d42c1f95df0cb40b5fa134e6c6115dfab1995cc2cbc19"


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def qualify(build):
    tests = run_path(str(EARLIER / "qualification.py"))
    checks = tests["checks"](HERE, build)
    restored = read(HERE / "restore.json")
    assert restored == dict(notebook=build["notebook"], clean=34, overwritten=34, packed=21)
    extra = {"handoff": 8, "prompt": 7, "grid": 8, "language": 10,
             "conditions": 10, "sign": 8, "lanes": 4, "play": 8,
             "gestures": 5, "letters": 5, "intent": 10, "preview": 8, "first_play": 3,
             "confidence": 5, "launch": 8, "drop": 4, "shot": 4,
             "board_scope": 6, "mouse": 5, "runner": 5, "poststart": 9,
             "caption": 5, "penalty": 4, "legend": 4, "hints": 7,
             "visible-jump": 7, "visible-disc": 6, "visible-drop": 8,
             "recovery-group": 8, "recovery-delivery": 8, "recovery-border": 10, "recovery-track": 6,
             "bindings-direction": 8, "bindings-discs": 10, "bindings-aim": 8, "bindings-columns": 12,
             "launch-columns": 13, "launch-aim": 10, "launch-drag": 9, "launch-runner": 10,
             "crossed-board": 12, "crossed-aim": 10, "crossed-drag": 8, "crossed-runner": 6,
             "continue-aim": 10, "continue-board": 14, "continue-drag": 8, "continue-runner": 8,
             "ground-board": 14, "ground-runner": 10,
             "ground-drag": 8, "ground-aim": 10}
    for key, number in extra.items():
        case = read(HERE / (key + "-tests.json"))
        assert case["passed"] and case["tests"] == number
        assert case["modules"] and all(build["files"][k] == pin for k, pin in case["modules"].items())
    added = {"roles": 10, "runner": 9, "grid": 6, "vision": 5}
    for name, count in added.items():
        case = read(HERE / f"contrast-{name}-tests.json")
        assert case["successful"] and case["tests"] == count
        assert case["modules"] and all(build["files"][k] == pin for k, pin in case["modules"].items())
    context = {"delivery": 9, "runner": 8, "launch": 8, "disc": 8}
    for name, count in context.items():
        case = read(HERE / f"intent-{name}-tests.json")
        assert case["successful"] and case["tests"] == count
        assert case["modules"] and all(build["files"][k] == pin for k, pin in case["modules"].items())
    resolved = {"key": 6, "drag": 7, "aim": 8, "field": 9}
    for name, count in resolved.items():
        case = read(HERE / f"resolve-{name}-tests.json")
        assert case["successful"] and case["tests"] == count
        assert case["modules"] and all(build["files"][k] == pin for k, pin in case["modules"].items())
    reference, current = read(HERE / "reference.json"), read(HERE / "transfer.json")
    assert reference["notebook"] == build["previous"] and current["notebook"] == build["notebook"]
    for sample in (reference, current):
        assert len(sample["deliveries"]) == 102 and sample["adverse"] == 408
        assert sum(row["tool"] == "drag" for row in sample["deliveries"].values()) == sample["matched"]
    prior = read(HERE / "starts-before.json")
    measured = read(HERE / "starts18.json")
    assert prior["notebook"] == build["previous"] and measured["notebook"] == build["notebook"]
    assert prior["order"] == measured["order"] and len(prior["order"]) == 17
    for key in ("runner", "drag"):
        table = measured[key]["space_by_screen"]
        assert len(table) == 17 and all(len(row) == 17 for row in table)
        assert all(flag in (0, 1) for row in table for flag in row)
        assert sum(map(sum, table)) == measured[key]["starts"]
        assert all(row[i] for i, row in enumerate(table))
        assert all(new >= old for a, b in zip(prior[key]["space_by_screen"], table, strict=True)
                   for old, new in zip(a, b, strict=True))
    assert run_path(str(HERE / "transfer.py"))["compare"](reference, current) == current["gained"]
    before = read(EARLIER / "intent/trial-audit.json")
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
    return dict(checks, additional=sum(extra.values()) + sum(added.values()) + sum(context.values()) + sum(resolved.values()), matches=comparison["current"],
                accurate_drags=current["matched"], crossed_starts={k: measured[k]["starts"] for k in ("runner", "drag")},
                max_ms=after["max_ms"])


def earlier_starts(build, plan, check):
    series = (("first", "."), ("second", "followup"), ("third", "transfer"),
              ("fourth", "meaning"), ("fifth", "confidence"), ("sixth", "scope"),
              ("seventh", "roles"), ("eighth", "readout"), ("ninth", "visible"), ("tenth", "recovery"),
              ("eleventh", "bindings"), ("twelfth", "launch"), ("thirteenth", "crossed"),
              ("fourteenth", "continue"), ("fifteenth", "ground"), ("sixteenth", "contrast"),
              ("seventeenth", "intent"))
    assert plan["books"]["trial"] == build["notebook"]
    baseline = EARLIER / "intent"
    totals = dict(previous=0, retained=0, correct=0, adverse_inputs=0)
    for name, folder in series:
        current = HERE / (name + ".json")
        prior = baseline / ("trial-openings.json" if name == "seventeenth" else current.name)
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
    assert totals["previous"] == totals["retained"] == 377
    assert totals["adverse_inputs"] == 0
    return totals


def input_after_entry(path, key, cards):
    """Read the actual input requests from the authenticated recordings."""
    timing = {}
    names = {f"pairs/{key}-{role}/turns.jsonl": role for role in cards}
    with tarfile.open(path / "cameras" / (key + ".tar.xz"), "r|xz") as archive:
        for member in archive:
            role = names.get(member.name)
            if role is None:
                continue
            assert member.isfile() and role not in timing
            raw = archive.extractfile(member).read()
            card = cards[role]
            assert sha256(raw).hexdigest() == card["evidence"]["turns.jsonl"]
            steps = [json.loads(line) for line in raw.splitlines()]
            assert [r["frame"] for r in steps] == list(range(4, 597, 4))
            active = [r["frame"] for r in steps if r["tool"] != "skip"]
            assert len(active) == card["active"]
            entry = card["entry_frame"]
            timing[role] = [frame for frame in active if entry and frame >= entry]
            if timing.keys() == cards.keys():
                return timing
    raise ValueError(f"Missing turns for {key}")


def continued_play(path, plan):
    games = read(path / "results.json")["games"]
    inputs = {k: input_after_entry(path, k, game["players"]) for k, game in games.items()}
    fps = plan["fps"]
    rows = {}
    for role in plan["books"]:
        times = {}
        for key, game in games.items():
            card = game["players"][role]
            events = card["events"]
            assert card["score"] == len(events) <= 8
            assert card["steps"] == 149 and card["receipts"] == 148 and card["pictures"] == 596
            assert card["relay_ms"]["maximum"] < 200
            entry = card["entry_frame"]
            first = events[0]["frame"] if events else None
            second = events[1]["frame"] if len(events) >= 2 else None
            assert first == card["first_point_frame"]
            if first:
                assert entry and entry < first
                assert first / fps == card["first_point_s"]
            if second:
                assert first < second and events[0]["request"] < events[1]["request"]
            moves = inputs[key][role]
            if first:
                assert moves and moves[0] < first
            times[key] = dict(inputs_after_entry=len(moves),
                              next_input_s=moves[0] / fps if moves else None,
                              idle=not card["active"], score=card["score"],
                              entry_s=card["entry_s"], first_s=card["first_point_s"],
                              second_s=second / fps if second else None,
                              entry_to_first_s=(first - entry) / fps if first else None,
                              first_to_second_s=(second - first) / fps if second else None)
        rows[role] = dict(entered=sum(t["entry_s"] is not None for t in times.values()),
                          acted=sum(bool(t["inputs_after_entry"]) for t in times.values()),
                          scored=sum(t["score"] > 0 for t in times.values()),
                          repeated=sum(t["score"] > 1 for t in times.values()),
                          idle=sum(t["idle"] for t in times.values()), times=times)
    return rows


def check_series(folder, pin, build, compare):
    path = HERE / folder
    plan = read(path / "registration.json")
    assert digest(path / "registration.json") == pin
    assert plan["books"]["trial"] == build["notebook"]
    assert plan["series"]["build"] == digest(HERE / "build.json")
    prior = EARLIER / "intent/fresh"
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
        games = HERE if folder == "fresh" else EARLIER / "intent"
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
    return dict(registration=pin, players=result["players"], versus=result["versus"],
                continued=continued_play(path, plan), passed=passed), result["openings"]


def evaluate():
    build = read(HERE / "build.json")
    assert build["previous"] == read(EARLIER / "intent/build.json")["notebook"]
    assert build["notebook"] == "55ff98cf590ca5a7148b9c9dbaf9682474a5580b7467986ec83dafa001817955"
    assert build["patches"]["resolve.patch"] == digest(HERE / "resolve.patch")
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
