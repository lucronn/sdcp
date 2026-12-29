"""Check the player, its matched comparisons and the evidence behind each count."""
from contextlib import redirect_stdout
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import tarfile
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
BEFORE = STUDY / "rematches"
GAMES = STUDY / "caption"
CONTROL = "d1c47f31d6fab97a9f26d570fa1c93eca1c57a68d3c3b5c2021008dc1aa5ca14"
PLAYER = "38f1f46f66bf6b204bc22343de59caec1a521056c551de2f5941d0f8e67dc9a7"
ORIGINAL = "719409d21d88e27ad193f899d1af35300068ca7d8f13946a4a1e274b2b069cb9"
SERIES = run_path(str(BEFORE / "verify.py"))["SERIES"]


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def tests(build):
    previous = read(BEFORE / "build.json")
    assert build["previous"] == previous["notebook"] == CONTROL
    assert build["notebook"] == PLAYER and build["parent"] == previous["parent"]
    assert build["patches"] == previous["patches"] | {"marked.patch": digest(HERE / "marked.patch")}
    files = build["files"]
    assert len(files) == 34 and files.keys() == previous["files"].keys()
    assert {name for name, pin in files.items() if pin != previous["files"][name]} == {"disc_board.py"}
    checks = run_path(str(STUDY / "qualification.py"))["checks"](HERE, build)
    assert read(HERE / "restore.json") == dict(notebook=PLAYER, clean=34, overwritten=34, packed=22)
    assert checks["upload_bytes"] <= 1048576 - 300 * 1024
    assert read(HERE / "serialization.json")["cells"] == 36

    suites = {path.name: read(path)["tests"] for path in BEFORE.glob("*-tests.json")}
    assert len(suites) == 79 and sum(suites.values()) == 646
    suites["marked-tests.json"] = 8
    receipt = read(HERE / "marked-tests.json")
    assert receipt["original"] == digest(BEFORE / "rematch/results.json") and receipt["frame"] == 232
    assert receipt["matched"] == 57 and receipt["reply"][0] == "click" and len(receipt["legal"]) == 8
    timing = read(HERE / "development-timing.json")
    assert timing["development"]["elapsed_ms"] >= timing["limit_ms"] == 200
    assert timing["final"] == timing["repeated"] == read(HERE / "rematches-tests.json")
    replay = timing["replay"]
    under_load = read(HERE / "replay-under-load.json")
    clean = read(HERE / "history.json")
    assert digest(HERE / "replay-under-load.json") == replay["first_report"]
    assert under_load["notebook"] == clean["notebook"] == PLAYER
    assert under_load["references"] == clean["references"]
    assert under_load["matching_actions"] == clean["matching_actions"] == 6109
    assert not under_load["passed"] and under_load["over_200ms"] == 1
    assert under_load["games"][replay["stream"]]["replay_and_validation_ms"] == replay["first"]
    assert clean["games"][replay["stream"]]["replay_and_validation_ms"] == replay["isolated"]
    times = [row["replay_and_validation_ms"]["maximum"] for row in clean["games"].values()]
    assert max(times) == replay["isolated_maximum"] < 200
    for name, count in suites.items():
        case = read(HERE / name)
        assert case["tests"] == count and case.get("successful", case.get("passed")), name
        assert case["modules"] and all(files[k] == pin for k, pin in case["modules"].items())
    checks["focused"] = sum(suites.values()) + checks.pop("new")
    checks.pop("road")  # Included in the inherited suites.
    assert checks["focused"] == 687
    return checks


def baseline(build, current_dir=HERE, prior_dir=BEFORE):
    earlier = read(prior_dir / "audit.json")
    current = read(current_dir / "audit.json")
    for game, group in earlier["cases"].items():
        for name, result in group["results"].items():
            if result["matched"]:
                assert current["cases"][game]["results"][name]["matched"]
    with TemporaryDirectory() as temp:
        root = Path(temp)
        (root / "reference-audit.json").symlink_to(STUDY / "reference-audit.json")
        (root / "trial-audit.json").symlink_to(current_dir / "audit.json")
        audit = run_path(str(STUDY / "qualification.py"))["replays"](root, build)
    assert audit["passed"] and audit["current"] >= 78
    assert current["max_ms"] < 200

    shots, prior = read(current_dir / "aim-transfer.json"), read(prior_dir / "aim-transfer.json")
    assert shots["modules"] == build["files"]
    assert shots["previous"] == digest(GAMES / "aim-before.json")
    run_path(str(GAMES / "aim_transfer.py"))["compare"](prior, shots)
    for key in ("original", "positive"):
        rows = shots["decisions"][key].values()
        assert sum(bool(x and x["tool"] == "click") for x in rows) == shots[key]
    assert shots["original"] == 18 and shots["positive"] >= 34 and shots["adverse"] == 72

    drops, old = read(current_dir / "transfer.json"), read(prior_dir / "transfer.json")
    assert drops["notebook"] == build["notebook"] and drops["adverse"] == old["adverse"] == 504
    assert drops["deliveries"].keys() == old["deliveries"].keys() and len(old["deliveries"]) == 126
    for key, row in old["deliveries"].items():
        if row["tool"] == "drag":
            assert row == drops["deliveries"][key]
    assert drops["matched"] == sum(row["tool"] == "drag" for row in drops["deliveries"].values()) >= 117

    starts, reference = read(current_dir / "starts19.json"), read(prior_dir / "starts19.json")
    assert starts["notebook"] == build["notebook"] and starts["order"] == reference["order"]
    for family in ("runner", "drag"):
        table = starts[family]["space_by_screen"]
        assert starts[family]["starts"] == sum(map(sum, table))
        for left, right in zip(reference[family]["space_by_screen"], table, strict=True):
            assert all(0 <= a <= b <= 1 for a, b in zip(left, right, strict=True))

    jpeg, older = read(current_dir / "jpeg.json"), read(prior_dir / "jpeg.json")
    assert jpeg["notebook"] == build["notebook"] and jpeg["qualities"] == older["qualities"]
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


def starts(plan, current_dir=HERE, prior_dir=BEFORE):
    check = run_path(str(STUDY / "summary.py"))["first_turns"]
    totals = dict(previous=0, retained=0, current=0, adverse_inputs=0, positive_cases=0)
    for name, study in SERIES:
        before = prior_dir / (name + ".json")
        after = current_dir / (name + ".json")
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


def rematch(build, pin, current_dir=HERE, prior_dir=BEFORE, prior_pin=ORIGINAL, first_disc=232):
    path = current_dir / "rematch"
    prior = prior_dir / "rematch"
    original, frozen = (read(folder / "registration.json") for folder in (prior, path))
    assert digest(prior / "registration.json") == prior_pin
    assert digest(path / "registration.json") == pin
    for field in ("cases", "sdk", "readers", "practice", "controls", "grid", "fps", "max_relay_ms"):
        assert frozen[field] == original[field]
    assert (frozen["grid"], frozen["fps"], frozen["max_relay_ms"]) == (4, 20, 200)
    assert frozen["books"] == dict(ranked=original["books"]["ranked"], reference=build["previous"], trial=build["notebook"])
    assert frozen["agents"]["trial"] == build["files"]
    assert frozen["agents"]["reference"] == original["agents"]["trial"]
    assert frozen["series"] == dict(notebook=build["notebook"], build=digest(current_dir / "build.json"))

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
        (root / "reference-openings.json").symlink_to(prior_dir / "nineteenth.json")
        (root / "trial-openings.json").symlink_to(current_dir / "nineteenth.json")
        result = run_path(str(STUDY / "summary.py"))["compare"](root, pin)
    scores = {role: {} for role in frozen["books"]}
    first = {}
    for name, game in current.items():
        actions = {}
        with tarfile.open(current_dir / "cameras" / (name + ".tar.xz"), "r:xz") as archive:
            for role, card in game["players"].items():
                member = archive.getmember(f"rematch/pairs/{name}-{role}/turns.jsonl")
                assert member.isfile()
                raw = archive.extractfile(member).read()
                assert sha256(raw).hexdigest() == card["evidence"]["turns.jsonl"]
                turns = [json.loads(line) for line in raw.splitlines()]
                assert [row["frame"] for row in turns] == list(range(4, 597, 4))
                assert max(row["relay_ms"] for row in turns) == card["relay_ms"]["maximum"] < 200
                assert card["score"] == len(card["events"]) <= 8
                assert sum(row["tool"] != "skip" for row in turns) == card["active"]
                actions[role] = [(row["tool"], row["params"]) for row in turns]
                scores[role][name] = card["score"]
        matched = game["comparisons"]["reference-trial"]
        pair = zip(actions["reference"], actions["trial"], strict=True)
        first[name] = next((i * 4 for i, (a, b) in enumerate(pair, 1) if a != b), None)
        assert first[name] == matched["first_difference"] == (first_disc if name == "discs" else None)
    totals = {role: sum(points.values()) for role, points in scores.items()}
    assert totals["reference"] == 41
    passed = (all(scores["trial"].values()) and totals["trial"] >= 41
              and not result["versus"]["reference"]["lost"])
    return dict(registration=pin, scores=scores, totals=totals, first_change=first,
                players=result["players"], versus=result["versus"], passed=passed)


def storage(pin, current_dir=HERE):
    path = current_dir / "cameras"
    table = read(path / "index.json")
    assert table["previous"] == ORIGINAL and table["registration"] == pin
    assert table["extended"] == digest(current_dir / "full/results.json")
    assert set(table["games"]) == set(read(current_dir / "rematch/registration.json")["cases"])
    for name, case in table["games"].items():
        pack = path / (name + ".tar.xz")
        assert digest(pack) == case["sha256"] and pack.stat().st_size == case["archived_bytes"]
    totals = {key: sum(row[key] for row in table["games"].values())
              for key in ("reused", "added", "archived_bytes", "complete_bytes")}
    totals["archived_bytes"] += (path / "index.json").stat().st_size
    return totals


def positions(frozen, seed):
    moves = run_path(str(STUDY.parent / "disc-placement/assess.py"))["moves"]
    prior = read(HERE / "previous-cases.json")
    current = read(HERE / "current-cases.json")
    both = ("reference", "trial")
    reports = dict(zip(both, (prior, current), strict=True))
    for role, report in reports.items():
        assert report["notebook"] == frozen["books"][role] and report["seed"] == seed
        assert report["modules"] == frozen["agents"][role] and len(report["cases"]) == 24
        assert "disc_board.py" in report["loaded"] and len(report["native"]) == 8
    legal = {role: dict(B=0, W=0) for role in both}
    invalid = dict.fromkeys(both, 0)
    adverse = dict.fromkeys(both, 0)
    controls = {"missing_flip", "missing_disc", "wrong_side", "broken_face"}
    seen = set()
    for i, (a, b) in enumerate(zip(prior["cases"], current["cases"], strict=True)):
        assert a.keys() == b.keys() and all(a[k] == b[k] for k in a if k != "actions")
        side, opponent = "BW"[i % 2], "WB"[i % 2]
        assert b["side"] == side and b["before"][b["reply"]] == "."
        assert moves(b["before"], opponent)[b["reply"]] == b["position"]
        assert sorted(moves(b["position"], side)) == b["legal"] and b["legal"]
        assert b["pictures"].keys() == controls | {"valid"}
        assert len(set(b["pictures"].values())) == 5
        seen.add(b["pictures"]["valid"])
        for role, row in zip(both, (a, b), strict=True):
            calls = row["actions"]
            assert calls.keys() == b["pictures"].keys()
            target = calls["valid"]
            legal[role][side] += int(target in b["legal"])
            invalid[role] += int(target is not None and target not in b["legal"])
            adverse[role] += sum(calls[name] is not None for name in controls)
    assert len(seen) == 24
    counts = {role: sum(row.values()) for role, row in legal.items()}
    gain = counts["trial"] - counts["reference"]
    passed = counts["trial"] >= 20 and gain >= 12 and not any(invalid.values()) and not any(adverse.values())
    return dict(seed=seed, positions=len(seen), valid=counts, by_side=legal, gained=gain,
                invalid=invalid, damaged=96, damaged_clicks=adverse, passed=passed)


def full_replays(frozen, record, current_dir=HERE):
    total = 0
    for role, player in record["players"].items():
        replay = read(current_dir / "full" / (role + "-replay.json"))
        assert replay["role"] == role and replay["notebook"] == player["notebook"] == frozen["books"][role]
        assert replay["modules"] == frozen["agents"][role]
        assert len(replay["native"]) == 8 and "disc_board.py" in replay["loaded"]
        game = replay["game"]
        assert game["ordered_requests"] == player["ordered_requests"] and game["controls"] == player["calls"]
        assert all(player["evidence"][k] == v for k, v in game["evidence"].items())
        assert game["matching_actions"] == game["calls"] == player["steps"] == 224
        assert game["verified_pictures"] == player["pictures"] == 896
        assert game["receipts"] == player["receipts"] == 223
        total += game["matching_actions"]
    assert total == 448
    return total


def samples(lab):
    from PIL import Image

    report = read(HERE / "samples.json")
    folder = lab / "pairs/discs-trial"
    assert report["frame"] == 232 and report["source"] == read(folder / "pictures.json")[57]["image"]
    assert report["reply"] == read(HERE / "marked-tests.json")["reply"]
    path = folder / "pictures" / (report["source"] + ".jpg")
    assert digest(path) == report["source"]
    with Image.open(path) as original:
        thumb = original.convert("RGB").resize((512, 320), Image.Resampling.BILINEAR)
    x, y, width, height = report["box"]
    white = {}
    for square, row in (("h7", 6), ("h5", 4)):
        record = report["cells"][square]
        assert record["center"] == [x + 7.5 * width / 8, y + (row + .5) * height / 8]

        def sample_ring(a, b):
            points = []
            for dx, dy in ((-a, 0), (a, 0), (0, -a), (0, a), (-b, -b), (-b, b), (b, -b), (b, b)):
                u, v = int(x + (7.5 + dx) * width / 8), int(y + (row + .5 + dy) * height / 8)
                rgb = thumb.getpixel((u, v))
                points.append([u, v, min(rgb) > 152 and max(rgb) - min(rgb) < 64])
            return points

        assert record["inner"] == sample_ring(.13, .1)
        assert record["outer"] == sample_ring(.24, .17) + sample_ring(.29, .205)
        white[square] = {k: sum(rgb[2] for rgb in record[k]) for k in ("inner", "outer")}
    assert white == {"h7": dict(inner=5, outer=16), "h5": dict(inner=0, outer=0)}
    return white


def matches(frozen, pin):
    short = read(HERE / "rematch/results.json")["games"]["discs"]
    plan = read(HERE / "full/plan.json")
    full = read(HERE / "full/results.json")
    assert digest(HERE / "full/plan.json") == full["plan"] == "43101f9fdba4d9b73f5d8dad6afb2cbd05bc5e821c944803e29667966a528241"
    assert plan["registration"] == pin and full["case"] == plan["case"] == dict(frozen["cases"]["discs"], seconds=45)
    assert plan["rules"] == digest(STUDY.parent / "disc-placement/assess.py")
    assert all(digest(HERE / file) == signature for file, signature in plan["checks"].items())
    assert set(full["players"]) == {"reference", "trial"} == set(plan["books"])
    assert all(plan["books"][k] == frozen["books"][k] for k in plan["books"])
    assert full["first_difference"] == full["matched_pictures"] == 232
    assert len({card["browser"] for card in full["players"].values()}) == 1
    replies = full_replays(frozen, full)
    restore = run_path(str(HERE / "cameras.py"))["restore"]
    prepare = run_path(str(HERE / "prepare.py"))["prepare"]
    assess = run_path(str(HERE / "whole.py"))["assess"]
    with TemporaryDirectory() as temp:
        root = Path(temp)
        lab = root / "rematch"
        with redirect_stdout(None):
            prepare(STUDY.parent, HERE / "build.json", lab)
        assert digest(lab / "archive.py") == frozen["files"]["archive.py"]
        restore(STUDY, run_path(str(lab / "archive.py")), HERE, root, ("discs",))
        white = samples(lab)
        boards = {30: assess(lab, STUDY.parent, short), 45: assess(root / "full", STUDY.parent, full)}
        assert boards[30] == read(HERE / "boards.json") and boards[45] == full["boards"]
        # Compare even the intervening images before the first different SDK reply.
        for folder in (lab, root / "full"):
            frames = [read(folder / "pairs" / ("discs-" + role) / "pictures.json") for role in plan["books"]]
            assert frames[0][:58] == frames[1][:58]
    summary = {}
    for seconds, records in boards.items():
        reference, trial = records["reference"], records["trial"]
        assert (reference["placements"], reference["black"], reference["white"]) == (11, 1, 25)
        assert not reference["terminal"] and len(reference["legal"]["B"]) == 8
        assert trial["history"][:len(reference["history"])] == reference["history"]
        first = trial["history"][len(reference["history"])]
        assert first["request"] == 232 and first["square"] == "h5"
        summary[str(seconds)] = {role: {k: v for k, v in board.items() if k != "history"}
                                 for role, board in records.items()}
    timings = {role: card["relay_ms"]["maximum"] for role, card in full["players"].items()}
    assert max(timings.values()) < 200
    added = boards[45]["trial"]["placements"] - boards[45]["reference"]["placements"]
    passed = added >= 12 and boards[45]["trial"]["terminal"]
    return dict(results=summary, white_samples=white, extra_placements=added, replayed=replies,
                maximum_ms=timings, passed=passed)


def original_clock(pin):
    record = read(HERE / "first-clock-check.json")
    assert record["registration"] == pin and record["notebook"] == PLAYER
    assert not record["passed"] and set(record["repeat"]) == {"aim", "discs"}
    accepted = read(HERE / "rematch/results.json")["games"]
    assert accepted.keys() == record["games"].keys()
    for game, item in record["games"].items():
        assert len(item["missing"]) == item["clocks"]["missed_observations"] == 149 - item["steps"]
        replacement = accepted[game]["players"]["trial"]
        if game in record["repeat"]:
            gap, = item["gaps"]
            assert gap["next_frame"] - gap["frame"] == 8 and item["missing"] == [gap["frame"] + 4]
            assert item["peak_ms"] == gap["relay_ms"]
            assert item["evidence"] != replacement["evidence"]
        else:
            assert item["evidence"] == replacement["evidence"] and item["peak_ms"] < 200
    return dict(gaps={k: record["games"][k]["gaps"] for k in record["repeat"]}, passed=False)


def evaluate():
    build = read(HERE / "build.json")
    pin = "d07307bfb46ddecbee40b07c82ce50aabf35e39f881b66ed20d8f7f17b6429c7"
    frozen = read(HERE / "rematch/registration.json")
    link = read(HERE / "registration.json")
    assert link["short"] == pin and link["long"] == digest(HERE / "full/plan.json")
    assert link["comment"] == f"https://github.com/lucronn/sdcp/issues/399#issuecomment-{link['seed']}"
    series = rematch(build, pin)
    generated = positions(frozen, link["seed"])
    outcome = matches(frozen, pin)
    original = original_clock(pin)
    return dict(notebook=build["notebook"], qualification=tests(build), earlier=baseline(build),
                initial_browser_clock=original,
                openings=starts(frozen), rematch=series, positions=generated, discs=outcome, storage=storage(pin),
                passed=original["passed"] and series["passed"] and generated["passed"] and outcome["passed"])


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Keep assertions enabled")
    print(json.dumps(evaluate(), indent=2, allow_nan=False))
