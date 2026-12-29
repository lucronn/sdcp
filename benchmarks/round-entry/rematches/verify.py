"""Check the player, its matched comparisons and the evidence behind each count."""
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
BEFORE = STUDY / "pairing"
GAMES = STUDY / "caption"
CONTROL = "5793a639c462a7fdcb984386a6de2b6b62f41b4d97cafffcd49b693848e82d78"
PLAYER = "d1c47f31d6fab97a9f26d570fa1c93eca1c57a68d3c3b5c2021008dc1aa5ca14"
ORIGINAL = "93d4cdf2b4c91b8c0764c3e2190df45d118af3535ac399b80f59ac073a6190fd"
SERIES = run_path(str(BEFORE / "verify.py"))["SERIES"]


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def tests(build):
    previous = read(BEFORE / "build.json")
    assert build["previous"] == previous["notebook"] == CONTROL
    assert build["notebook"] == PLAYER and build["parent"] == previous["parent"]
    assert build["patches"] == previous["patches"] | {"rematches.patch": digest(HERE / "rematches.patch")}
    files = build["files"]
    assert len(files) == 34 and files.keys() == previous["files"].keys()
    assert {name for name, pin in files.items() if pin != previous["files"][name]} == {"agent.py", "column_game.py"}
    checks = run_path(str(STUDY / "qualification.py"))["checks"](HERE, build)
    assert read(HERE / "restore.json") == dict(notebook=PLAYER, clean=34, overwritten=34, packed=22)
    assert checks["upload_bytes"] <= 1048576 - 300 * 1024
    assert read(HERE / "serialization.json")["cells"] == 36

    suites = {path.name: read(path)["tests"] for path in BEFORE.glob("*-tests.json")}
    assert len(suites) == 78 and sum(suites.values()) == 634
    suites["rematches-tests.json"] = 12
    receipt = read(HERE / "rematches-tests.json")
    assert receipt["original"] == digest(BEFORE / "rematch/results.json") and receipt["frame"] == 204
    for name, count in suites.items():
        case = read(HERE / name)
        assert case["tests"] == count and case.get("successful", case.get("passed")), name
        assert case["modules"] and all(files[k] == pin for k, pin in case["modules"].items())
    checks["focused"] = sum(suites.values()) + checks.pop("new")
    checks.pop("road")  # Included in the inherited suites.
    assert checks["focused"] == 679
    return checks


def baseline(build):
    earlier = read(BEFORE / "audit.json")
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
    assert shots["previous"] == digest(GAMES / "aim-before.json")
    run_path(str(GAMES / "aim_transfer.py"))["compare"](prior, shots)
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
        before = BEFORE / (name + ".json")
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


def rematch(build, pin):
    path = HERE / "rematch"
    prior = BEFORE / "rematch"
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
            assert digest(GAMES / "independent/games" / (name + ext)) == case[kind]
        for role, old in (("ranked", "ranked"), ("reference", "trial")):
            assert current[name]["players"][role] == earlier[name]["players"][old]

    # Use the existing judge for the three recordings and all 2,682 replies.
    with TemporaryDirectory() as scratch:
        root = Path(scratch)
        (root / "fresh").symlink_to(path)
        (root / "openings.py").symlink_to(STUDY / "openings.py")
        (root / "prompts").symlink_to(GAMES / "prompts")
        (root / "ranked-openings.json").symlink_to(GAMES / "ranked-openings.json")
        (root / "reference-openings.json").symlink_to(BEFORE / "nineteenth.json")
        (root / "trial-openings.json").symlink_to(HERE / "nineteenth.json")
        result = run_path(str(STUDY / "summary.py"))["compare"](root, pin)
    continued = run_path(str(GAMES / "verify.py"))["continued_play"](path, frozen)
    scores, totals = {}, {}
    for role in frozen["books"]:
        scores[role] = {game: item["score"] for game, item in continued[role]["times"].items()}
        totals[role] = sum(scores[role].values())
    assert totals["reference"] == 39
    boundary = run_path(str(HERE / "boundary.py"))["compare"](path, prior)
    assert boundary == read(HERE / "boundary.json")
    trial = continued["trial"]
    passed = (trial["scored"] == 6 and totals["trial"] >= 41 and boundary["verified"]
              and scores["trial"]["columns"] == boundary["score"] == 8
              and not result["versus"]["reference"]["lost"])
    return dict(registration=pin, scores=scores, totals=totals, continued=continued,
                players=result["players"], versus=result["versus"], passed=passed)


def variations(plan):
    source = run_path(str(HERE / "variations.py"))
    layouts = [(list(size), list(palette[:2]), palette[2])
               for size in source["SIZES"] for palette in source["PALETTES"]]
    assert len(layouts) == 12
    results = {}
    for study, role in (("previous", "reference"), ("current", "trial")):
        data = read(HERE / (study + "-cases.json"))
        assert data["modules"] == {k: plan["agents"][role][k] for k in ("agent.py", "column_game.py")}
        entered = returned = wrong = paired = 0
        for layout, row in zip(layouts, data["cases"], strict=True):
            assert layout == (row["view"], row["colors"], row["rule"])
            moves = row["moves"]
            if not moves:
                assert row["resumed"] is None and row["moved_grid_clicks"] is None
                continue
            entered += 1
            board = {}
            for turn, column in enumerate(moves):
                assert 0 <= column < 7
                assert not any(source["has_line"](board, i) for i in (0, 1))
                source["place"](board, column, turn % 2)
            assert source["has_line"](board, 0)
            paired += 1
            wrong += row["moved_grid_clicks"]
            if row["resumed"] is not None:
                assert row["resumed"] == moves[0]
                returned += 1
        results[role] = dict(started=entered, resumed=returned, moved_boards=paired, wrong=wrong)
    results["passed"] = results["trial"] == dict(started=12, resumed=12, moved_boards=12, wrong=0)
    return results


def storage(pin):
    path = HERE / "rematch/cameras"
    table = read(path / "index.json")
    assert table["previous"] == ORIGINAL and table["registration"] == pin
    assert set(table["games"]) == set(read(HERE / "rematch/registration.json")["cases"])
    for name, case in table["games"].items():
        pack = path / (name + ".tar.xz")
        assert digest(pack) == case["sha256"] and pack.stat().st_size == case["archived_bytes"]
    totals = {key: sum(row[key] for row in table["games"].values())
              for key in ("reused", "added", "archived_bytes", "complete_bytes")}
    totals["archived_bytes"] += (path / "index.json").stat().st_size
    return totals


def evaluate():
    book = read(HERE / "build.json")
    plan = read(HERE / "rematch/registration.json")
    pin = "719409d21d88e27ad193f899d1af35300068ca7d8f13946a4a1e274b2b069cb9"
    series = rematch(book, pin)
    generated = variations(plan)
    return dict(notebook=book["notebook"], qualification=tests(book), earlier=baseline(book),
                openings=starts(plan), rematch=series, variations=generated, storage=storage(pin),
                passed=series["passed"] and generated["passed"])


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Keep assertions enabled")
    print(json.dumps(evaluate(), indent=2, allow_nan=False))
