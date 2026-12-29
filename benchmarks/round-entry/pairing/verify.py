"""Check the player, its matched comparisons and the evidence behind each count."""
from hashlib import sha256
import json
from math import dist
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
BEFORE = STUDY / "caption"
CONTROL = "fd6401005c4c20e99d58073f81b34865a7c34c5f39a228a745c7223a9cbbcf86"
PLAYER = "5793a639c462a7fdcb984386a6de2b6b62f41b4d97cafffcd49b693848e82d78"
ORIGINAL = "746a0c385d8c62117372b10501fb67c4e5ced72c3e7a0c1d2183b138f4e87736"
SERIES = (
    ("first", "."), ("second", "followup"), ("third", "transfer"),
    ("fourth", "meaning"), ("fifth", "confidence"), ("sixth", "scope"),
    ("seventh", "roles"), ("eighth", "readout"), ("ninth", "visible"),
    ("tenth", "recovery"), ("eleventh", "bindings"), ("twelfth", "launch"),
    ("thirteenth", "crossed"), ("fourteenth", "continue"), ("fifteenth", "ground"),
    ("sixteenth", "contrast"), ("seventeenth", "intent"), ("eighteenth", "resolve"),
    ("nineteenth", "caption"),
)


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def tests(build):
    previous = read(BEFORE / "build.json")
    assert build["previous"] == previous["notebook"] == CONTROL
    assert build["notebook"] == PLAYER and build["parent"] == previous["parent"]
    assert build["patches"] == previous["patches"] | {"pairing.patch": digest(HERE / "pairing.patch")}
    files = build["files"]
    assert len(files) == 34 and files.keys() == previous["files"].keys()
    assert {name for name, pin in files.items() if pin != previous["files"][name]} == {"agent.py", "targeting.py"}
    checks = run_path(str(STUDY / "qualification.py"))["checks"](HERE, build)
    assert read(HERE / "restore.json") == dict(notebook=PLAYER, clean=34, overwritten=34, packed=22)
    assert checks["upload_bytes"] <= 1048576 - 300 * 1024
    assert read(HERE / "serialization.json")["cells"] == 36

    suites = {path.name: read(path)["tests"] for path in BEFORE.glob("*-tests.json")}
    assert len(suites) == 77 and sum(suites.values()) == 621
    suites["pairing-tests.json"] = 13
    for name, count in suites.items():
        case = read(HERE / name)
        assert case["tests"] == count and case.get("successful", case.get("passed")), name
        assert case["modules"] and all(files[k] == pin for k, pin in case["modules"].items())
    checks["focused"] = sum(suites.values()) + checks.pop("new")
    checks.pop("road")  # Included in the 77 inherited suites.
    assert checks["focused"] == 667
    return checks


def baseline(build):
    earlier = read(BEFORE / "trial-audit.json")
    current = read(HERE / "audit.json")
    for game, group in earlier["cases"].items():
        for name, result in group["results"].items():
            if result["matched"]:
                assert current["cases"][game]["results"][name]["matched"]
    with TemporaryDirectory() as temp:
        root = Path(temp)
        (root / "reference-audit.json").symlink_to(STUDY / "reference-audit.json")
        (root / "trial-audit.json").symlink_to(HERE / "audit.json")
        audit = run_path(str(STUDY / "qualification.py"))["replays"](root, build)
    assert audit["passed"] and audit["current"] >= 78
    assert current["max_ms"] < 200

    shots, prior = read(HERE / "aim-transfer.json"), read(BEFORE / "aim-transfer.json")
    assert shots["modules"] == build["files"]
    assert shots["previous"] == digest(BEFORE / "aim-before.json")
    run_path(str(BEFORE / "aim_transfer.py"))["compare"](prior, shots)
    for key in ("original", "positive"):
        rows = shots["decisions"][key].values()
        assert sum(bool(x and x["tool"] == "click") for x in rows) == shots[key]
    assert shots["original"] == 18 and shots["positive"] >= 34 and shots["adverse"] == 72

    drops, old = read(HERE / "transfer.json"), read(BEFORE / "transfer.json")
    assert drops["notebook"] == PLAYER and drops["adverse"] == old["adverse"] == 504
    assert drops["deliveries"].keys() == old["deliveries"].keys() and len(old["deliveries"]) == 126
    for key, row in old["deliveries"].items():
        if row["tool"] == "drag":
            assert row == drops["deliveries"][key]
    assert drops["matched"] == sum(row["tool"] == "drag" for row in drops["deliveries"].values()) >= 117

    starts, reference = read(HERE / "starts19.json"), read(BEFORE / "starts19.json")
    assert starts["notebook"] == PLAYER and starts["order"] == reference["order"]
    for family in ("runner", "drag"):
        table = starts[family]["space_by_screen"]
        assert starts[family]["starts"] == sum(map(sum, table))
        for left, right in zip(reference[family]["space_by_screen"], table, strict=True):
            assert all(0 <= a <= b <= 1 for a, b in zip(left, right, strict=True))

    jpeg, older = read(HERE / "jpeg.json"), read(BEFORE / "jpeg.json")
    assert jpeg["notebook"] == PLAYER and jpeg["qualities"] == older["qualities"]
    for a, b in zip(older["cases"], jpeg["cases"], strict=True):
        assert all(a[k] == b[k] for k in ("series", "game", "jpeg"))
        assert b["original"] and all(not x or y for x, y in zip(a["recoded"], b["recoded"], strict=True))
    assert len(jpeg["cases"]) == jpeg["originals"] == 54
    recoded = sum(sum(case["recoded"]) for case in jpeg["cases"])
    assert recoded >= 642 and 648 - recoded == jpeg["changed"]
    return dict(earlier_traces=audit["current"], accurate_drops=drops["matched"], adverse_drops=drops["adverse"],
                original_hits=shots["original"], reworded_hits=shots["positive"], adverse_shots=shots["adverse"],
                originals=jpeg["originals"], recoded=recoded,
                starts={k: starts[k]["starts"] for k in ("runner", "drag")})


def starts(plan):
    check = run_path(str(STUDY / "summary.py"))["first_turns"]
    totals = dict(previous=0, retained=0, current=0, adverse_inputs=0, positive_cases=0)
    for name, study in SERIES:
        before = BEFORE / ("trial-openings.json" if study == "caption" else name + ".json")
        after = HERE / (name + ".json")
        with TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "openings.py").symlink_to(STUDY / "openings.py")
            (root / "prompts").symlink_to(STUDY / study / "prompts")
            (root / "trial-openings.json").symlink_to(after)
            (root / "reference-openings.json").symlink_to(before)
            a = check(root, plan, "reference")
            b = check(root, plan, "trial")
        totals["previous"] += a["correct"]
        totals["current"] += b["correct"]
        totals["adverse_inputs"] += b["adverse_inputs"]
        old, new = read(before)["games"], read(after)["games"]
        for family, group in old.items():
            assert group["requests"] == new[family]["requests"]
            for x, y in zip(group["positive"], new[family]["positive"], strict=True):
                assert x["expected"] == y["expected"]
                totals["positive_cases"] += 1
                totals["retained"] += int(x["matched"] and y["matched"])
    assert totals["previous"] == totals["retained"] == 417
    assert totals["adverse_inputs"] == 0 and totals["positive_cases"] == 456
    return totals


def verify_hit(challenge, layout, skill, item):
    events = item["events"]
    first, last = events[0], events[-1]
    assert last["tool"] == skill and last["frame"] == (12 if skill == "drag" else 16)
    assert all(reply["tool"] == "skip" for reply in events[1:-1])
    start, release = item["span"]
    assert start == last["frame"] + 4 and start < release
    params = last["params"]
    assert params.get("button", "left") == "left"
    point = (params["x"], params["y"])
    if skill == "drag":
        assert first["tool"] == "press_key" and first["params"]["key"] == layout["key"]
        assert dist(point, layout["pickup"]) <= 3
        assert dist((params["x2"], params["y2"]), layout["drop"]) <= 3
        return
    assert first["tool"] == "click" and (start, release) == (20, 22)
    for frame in range(last["frame"], release + 1):
        tick = frame - last["frame"] + 3
        obstacles = challenge["barriers"](layout, tick, False)
        assert all(dist(point, obj) > layout["radius"] for obj in obstacles)
        if frame >= start:
            assert dist(point, challenge["target"](layout, tick)) <= layout["radius"]


def transfer(reference, current, generator, seed):
    challenge = run_path(str(generator))
    layouts = json.loads(json.dumps(list(challenge["layouts"](seed))))
    assert len(layouts) == 24
    expected = {(size, a, b) for size in challenge["SIZES"] for a, b in challenge["PAIRS"]}
    assert {(tuple(row["size"]), row["first"], row["second"]) for row in layouts} == expected
    inputs = []
    maximum = []
    for data, pin in ((reference, CONTROL), (current, PLAYER)):
        assert data["notebook"] == pin and data["generator"] == digest(generator)
        assert data["seed"] == seed and [r["layout"] for r in data["rows"]] == layouts
        assert challenge["summarize"](data["rows"]) == data["summary"]
        signatures, times = [], []
        for row in data["rows"]:
            for skill, axis in (("drag", challenge["DRAG"]), ("click", challenge["AIM"])):
                pairs = [(form, bad) for form in axis for bad in (False, True)]
                for (form, bad), item in zip(pairs, row[skill], strict=True):
                    assert (item["variant"], item["adverse"]) == (form, bad)
                    signatures.append(item["input_sha256"])
                    events = item["events"]
                    assert [event["frame"] for event in events] == list(range(4, 4 * len(events) + 1, 4))
                    times.extend(e["ms"] for e in events)
                    if item["code"] == "success":
                        assert not bad
                        verify_hit(challenge, row["layout"], skill, item)
                    elif item["code"] in ("withheld", "skip"):
                        assert bad == (item["code"] == "withheld")
                        assert not item["span"] and events[-1]["tool"] == "skip"
                        assert all(e["tool"] == "skip" for e in events[1:])
                    else:
                        assert item["code"] in ("wrong", "unsafe", "late")
        assert len(signatures) == 384 and min(times) >= 0
        inputs.append(signatures)
        maximum.append(max(times))

    assert inputs[0] == inputs[1] and reference["pillow"] == current["pillow"]
    passed = max(maximum) < 200
    totals = {}
    for skill in ("drag", "click"):
        prior, trial = (report["summary"][skill] for report in (reference, current))
        assert trial["total"] == prior["total"] == 96
        old, new = prior["counts"], trial["counts"]
        outcomes = {name: new.get(name, 0) for name in ("success", "withheld", "skip", "wrong", "unsafe", "late")}
        totals[skill] = dict(previous=old.get("success", 0), previous_counts=old, eligible=96,
                             gain=outcomes["success"] - old.get("success", 0), **outcomes)
        passed &= outcomes["success"] > old.get("success", 0) and outcomes["success"] / 96 >= .8
        passed &= outcomes["withheld"] == 96 and not any(outcomes[k] for k in ("wrong", "unsafe", "late"))
    return dict(seed=seed, generator=digest(generator), sizes=len(challenge["SIZES"]),
                color_pairs=len(challenge["PAIRS"]), maximum_ms=maximum, results=totals, passed=passed)


def rematch(build, pin):
    path = HERE / "rematch"
    prior = BEFORE / "fresh"
    original, frozen = (read(folder / "registration.json") for folder in (prior, path))
    assert digest(prior / "registration.json") == ORIGINAL
    assert digest(path / "registration.json") == pin
    for field in ("cases", "sdk", "readers", "practice", "controls", "grid", "fps", "max_relay_ms"):
        assert frozen[field] == original[field]
    assert (frozen["grid"], frozen["fps"], frozen["max_relay_ms"]) == (4, 20, 200)
    assert frozen["books"] == dict(ranked=original["books"]["ranked"], reference=CONTROL, trial=PLAYER)
    assert frozen["agents"]["trial"] == build["files"]
    assert frozen["agents"]["reference"] == original["agents"]["trial"]
    assert frozen["series"] == dict(notebook=PLAYER, build=digest(HERE / "build.json"))

    earlier = read(prior / "results.json")["games"]
    current = read(path / "results.json")["games"]
    for name, case in frozen["cases"].items():
        assert case["seconds"] == 30
        for ext, kind in ((".html", "html"), (".json", "manifest")):
            assert digest(BEFORE / "independent/games" / (name + ext)) == case[kind]
        for role, old in (("ranked", "ranked"), ("reference", "trial")):
            assert current[name]["players"][role] == earlier[name]["players"][old]

    # Use the existing judge for the three recordings and all 2,682 replies.
    with TemporaryDirectory() as scratch:
        root = Path(scratch)
        (root / "fresh").symlink_to(path)
        (root / "openings.py").symlink_to(STUDY / "openings.py")
        (root / "prompts").symlink_to(BEFORE / "prompts")
        (root / "ranked-openings.json").symlink_to(BEFORE / "ranked-openings.json")
        (root / "reference-openings.json").symlink_to(BEFORE / "trial-openings.json")
        (root / "trial-openings.json").symlink_to(HERE / "nineteenth.json")
        result = run_path(str(STUDY / "summary.py"))["compare"](root, pin)
    continued = run_path(str(BEFORE / "verify.py"))["continued_play"](path, frozen)
    scores, totals = {}, {}
    for role in frozen["books"]:
        scores[role] = {game: item["score"] for game, item in continued[role]["times"].items()}
        totals[role] = sum(scores[role].values())
    assert totals["reference"] == 23
    for game in ("drag", "aim"):
        before = continued["reference"]["times"][game]
        assert before["entry_s"] and before["score"] == before["inputs_after_entry"] == 0
    changed = continued["trial"]["times"]
    passed = (continued["trial"]["scored"] == 6 and totals["trial"] >= 31
              and not result["versus"]["reference"]["lost"]
              and all(changed[game]["second_s"] for game in ("drag", "aim")))
    return dict(registration=pin, scores=scores, totals=totals, continued=continued,
                players=result["players"], versus=result["versus"], passed=passed)


def first_gestures(pin):
    trace = read(HERE / "motion.json")
    games = read(HERE / "rematch/results.json")["games"]
    assert trace["registration"] == pin and trace["notebook"] == PLAYER
    gestures = {}
    for game, tool, turn in (("drag", "drag", 12), ("aim", "click", 16)):
        row = trace["games"][game]
        assert row["earlier"] == "skip" and row["tool"] == tool and row["frame"] == turn
        assert row["points"] == games[game]["players"]["trial"]["events"]
        assert row["receipt"]["ok"] and row["receipt"]["frame"] == turn + 4
        first = row["points"][0] if row["points"] else None
        if first:
            assert first["request"] >= turn and first["effect"] <= first["frame"]
        gestures[game] = dict(frame=turn, params=row["params"], relay_ms=row["relay_ms"],
                              first_score_frame=first["frame"] if first else None)
    observation = trace["games"]["aim"]["measurements"]
    assert list(map(len, observation["strict"])) == [2, 3, 3, 2]
    assert list(map(len, observation["protected"])) == [3] * 4
    fit = observation["selected"]
    assert fit in observation["fits"] and fit["target"] and fit["delay"] == 4
    assert fit["forecast"] == observation["aim"]
    assert gestures["aim"]["params"] == dict(zip(("x", "y"), fit["forecast"], strict=True))
    drop = trace["games"]["drag"]["measurements"]
    pickup, release = drop["endpoints"][0]
    assert gestures["drag"]["params"] == dict(x=pickup[0], y=pickup[1], x2=release[0], y2=release[1])
    return gestures


def evaluate():
    book = read(HERE / "build.json")
    plan = read(HERE / "rematch/registration.json")
    series = rematch(book, "93d4cdf2b4c91b8c0764c3e2190df45d118af3535ac399b80f59ac073a6190fd")
    previous, current = (read(HERE / f"seed-{name}.json") for name in ("reference", "current"))
    assert previous["modules"] == plan["agents"]["reference"]
    assert current["modules"] == book["files"]
    generator = HERE / "challenge.py"
    assert digest(generator) == "6b114e7b0eae60175a00776a63284e1a333ef298e09557fcab2ad6e3e8f5599c"
    check = transfer(previous, current, generator, 8193932305)
    return dict(notebook=book["notebook"], qualification=tests(book), earlier=baseline(book),
                openings=starts(plan), rematch=series, first_gestures=first_gestures(series["registration"]),
                generated=check,
                passed=series["passed"] and check["passed"])


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Keep assertions enabled")
    print(json.dumps(evaluate(), indent=2, allow_nan=False))
