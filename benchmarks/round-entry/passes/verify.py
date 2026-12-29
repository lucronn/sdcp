"""Check the registered comparison, including the failed 17-move control."""
from contextlib import redirect_stdout
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
PRIOR = STUDY / "marked"
EARLIER = run_path(str(PRIOR / "verify.py"))
digest, read = EARLIER["digest"], EARLIER["read"]
PREVIOUS = "d07307bfb46ddecbee40b07c82ce50aabf35e39f881b66ed20d8f7f17b6429c7"
REGISTRATION = "b7b4f45fc4fc15e759e5d9114239b6aa48b615433f8c20cf417e242de8676554"
EXTENDED = "74cd549ae0708540b3a9c33ad6f84d142a7aa58e8afd213fb296fceed97b5a27"
PLAYER = "1f27c36662522f90fa4952058486694b32d55a95cb178bb50eefec5d69beb29d"


def brief_timings():
    names = ("audit-first.json", "audit.json", "audit-confirm.json")
    reports = [read(HERE / name) for name in names]
    first, isolated, repeat = reports
    durations = ("median_ms", "p95_ms", "max_ms")
    for report in reports:
        for field in ("notebook", "modules", "code", "judge", "fresh", "inputs", "sdk", "calls", "totals"):
            assert report[field] == first[field]
        rows = [row for case in report["cases"].values() for row in case["results"].values()]
        assert len(rows) == 96 and report["calls"] == sum(row["calls"] for row in rows)
        assert report["max_ms"] == max(row["max_ms"] for row in rows)
        # Compare each action and its inputs after removing only the three clock measurements.
        for row in rows:
            for field in durations:
                del row[field]
        assert report["cases"] == first["cases"]
    assert first["max_ms"] >= 200 > max(isolated["max_ms"], repeat["max_ms"])
    return dict(first=first["max_ms"], isolated=isolated["max_ms"], confirmation=repeat["max_ms"])


def tests(build):
    before = read(PRIOR / "build.json")
    assert build["previous"] == before["notebook"] == "38f1f46f66bf6b204bc22343de59caec1a521056c551de2f5941d0f8e67dc9a7"
    assert build["notebook"] == PLAYER and build["parent"] == before["parent"]
    assert build["patches"] == before["patches"] | {"passes.patch": digest(HERE / "passes.patch")}
    modules = build["files"]
    assert len(modules) == 34 and modules.keys() == before["files"].keys()
    assert {name for name in modules if modules[name] != before["files"][name]} == {"agent.py", "disc_board.py"}
    review = run_path(str(STUDY / "qualification.py"))["checks"](HERE, build)
    assert read(HERE / "restore.json") == dict(notebook=PLAYER, clean=34, overwritten=34, packed=22)
    assert review["upload_bytes"] <= 1048576 - 300 * 1024
    assert read(HERE / "serialization.json")["cells"] == 36
    suites = {path.name: read(path)["tests"] for path in PRIOR.glob("*-tests.json")}
    assert len(suites) == 80 and sum(suites.values()) == 654
    suites["pass-tests.json"] = 10
    for name, count in suites.items():
        case = read(HERE / name)
        assert case["tests"] == count and case.get("successful", case.get("passed")), name
        assert case["modules"] and all(modules[k] == pin for k, pin in case["modules"].items()), name
    review["focused"] = sum(suites.values()) + review.pop("new")
    review.pop("road")
    assert review["focused"] == 697
    review["brief_maximum_ms"] = brief_timings()
    timing = read(HERE / "development-timing.json")
    assert timing["shared"]["elapsed_ms"] >= 200 and timing["shared"]["frame"] == 4
    assert timing["isolated"] == timing["confirmation"] == read(HERE / "caption-drag-tests.json")
    pass_test = read(HERE / "pass-tests.json")
    assert pass_test["original"] == digest(PRIOR / "full/results.json")
    assert pass_test["frame"] == 340 and pass_test["matched"] == 84 and len(pass_test["legal"]) == 14
    assert pass_test["reply"][0] == "click"
    original = read(PRIOR / "current-cases.json")
    replay = read(HERE / "marked-retained.json")
    assert replay["notebook"] == PLAYER and replay["modules"] == modules and len(replay["native"]) == 8
    assert replay["seed"] == original["seed"] and replay["cases"] == original["cases"]
    return dict(review, marked_retained=len(replay["cases"]))


def positions(frozen, seed):
    moves = run_path(str(STUDY.parent / "disc-placement/assess.py"))["moves"]
    roles = ("reference", "trial")
    reports = [read(HERE / (name + "-cases.json")) for name in ("previous", "current")]
    for role, report in zip(roles, reports, strict=True):
        assert report["notebook"] == frozen["books"][role]
        assert report["seed"] == seed and len(report["cases"]) == 24 and len(report["native"]) == 8
        assert all(frozen["agents"][role][name] == pin for name, pin in report["modules"].items())
    assert reports[0]["games"] == reports[1]["games"]
    controls = {"missing_disc", "missing_flip", "refused", "damaged"}
    successes = {role: dict(B=0, W=0) for role in roles}
    wrong = dict.fromkeys(roles, 0)
    errors = dict.fromkeys(roles, 0)
    seen = set()
    for i, (a, b) in enumerate(zip(reports[0]["cases"], reports[1]["cases"], strict=True)):
        assert a.keys() == b.keys() and all(a[k] == b[k] for k in a if k != "actions")
        side, rival = "BW"[i % 2], "WB"[i % 2]
        assert b["side"] == side and moves(b["before"], side)[b["target"]] == b["after"]
        assert not moves(b["after"], rival) and b["legal"] == sorted(moves(b["after"], side))
        assert b["legal"] and b["pictures"].keys() == controls | {"valid"}
        assert b["pictures"]["valid"] == b["pictures"]["refused"]
        assert len(set(b["pictures"].values())) == 4
        seen.add(b["pictures"]["valid"])
        for role, row in zip(roles, (a, b), strict=True):
            calls = row["actions"]
            assert set(calls) == controls | {"valid"}
            chosen = calls["valid"]
            successes[role][side] += int(chosen in b["legal"])
            wrong[role] += int(chosen is not None and chosen not in b["legal"])
            errors[role] += sum(calls[name] is not None for name in controls)
    assert len(seen) == 24
    total = {role: sum(row.values()) for role, row in successes.items()}
    gain = total["trial"] - total["reference"]
    passed = total["trial"] >= 20 and gain >= 12 and not any(wrong.values()) and not any(errors.values())
    return dict(seed=seed, games=reports[1]["games"], cases=len(seen), correct=total, by_side=successes,
                gained=gain, illegal=wrong, controls=96, incorrect_clicks=errors, passed=passed)


def boards(frozen):
    short = read(HERE / "rematch/results.json")["games"]["discs"]
    plan = read(HERE / "full/plan.json")
    long = read(HERE / "full/results.json")
    prior = read(PRIOR / "full/results.json")
    assert plan["prior"] == digest(PRIOR / "full/results.json") == "3096616c85711da0076ffc70e27917c5a5172e2d86ceaf5df08a0c903052273d"
    assert digest(HERE / "full/plan.json") == long["plan"] == EXTENDED
    assert plan["registration"] == REGISTRATION and long["case"] == plan["case"] == prior["case"]
    assert long["case"] == dict(frozen["cases"]["discs"], seconds=45)
    assert plan["rules"] == digest(STUDY.parent / "disc-placement/assess.py")
    for key, path in (("checks", HERE), ("earlier", PRIOR)):
        assert all(digest(path / file) == signature for file, signature in plan[key].items())
    assert set(long["players"]) == {"reference", "trial"} == set(plan["books"])
    assert all(plan["books"][k] == frozen["books"][k] for k in plan["books"])
    assert long["players"]["reference"] == prior["players"]["trial"]
    assert long["first_difference"] == long["matched_pictures"] == 340
    assert len({card["browser"] for card in long["players"].values()}) == 1
    replies = EARLIER["full_replays"](frozen, long, HERE)
    restore = run_path(str(PRIOR / "cameras.py"))["restore"]
    prepare = run_path(str(HERE / "prepare.py"))["prepare"]
    assess = run_path(str(PRIOR / "whole.py"))["assess"]
    with TemporaryDirectory() as temp:
        root = Path(temp)
        lab = root / "rematch"
        with redirect_stdout(None):
            prepare(STUDY.parent, HERE / "build.json", lab)
        assert digest(lab / "archive.py") == frozen["files"]["archive.py"]
        restore(STUDY, run_path(str(lab / "archive.py")), HERE, root, ("discs",))
        boards = {30: assess(lab, STUDY.parent, short), 45: assess(root / "full", STUDY.parent, long)}
        assert boards[30] == read(HERE / "boards.json") and boards[45] == long["boards"]
        measure = run_path(str(HERE / "last_move.py"))["measure"]
        pixels = measure(root / "full/pairs/discs-trial", read(PRIOR / "samples.json")["box"])
        assert pixels == read(HERE / "last-move.json")
        samples = pixels["samples"]
        assert len(samples) == 16 and all(sample["dark"] for sample in samples)
        rejected = [sample for sample in samples if not sample["accepted"]]
        assert len(rejected) == 1 and rejected[0]["contrast"] == 49 < pixels["minimum"]
        for folder in (lab, root / "full"):
            packets = [read(folder / "pairs" / ("discs-" + role) / "pictures.json") for role in plan["books"]]
            assert [r["recent"] for r in packets[0][:85]] == [r["recent"] for r in packets[1][:85]]
    results = {}
    for seconds, pair in boards.items():
        ref, trial = pair["reference"], pair["trial"]
        assert ref["placements"] == 17 and ref["last_change"] == 339 and not ref["terminal"]
        assert ref["passes"] == [dict(frame=339, side="W")] and len(ref["legal"]["B"]) == 14
        assert not ref["legal"]["W"] and (ref["black"], ref["white"]) == (12, 25)
        assert trial["history"][:len(ref["history"])] == ref["history"]
        turn = trial["history"][len(ref["history"])]
        assert turn["request"] == 340 and turn["receipt"] == 344 and turn["square"] in ref["legal"]["B"]
        results[str(seconds)] = {role: {k: v for k, v in board.items() if k != "history"}
                                 for role, board in pair.items()}
    final = boards[45]["trial"]
    old = prior["boards"]["reference"]
    assert old["placements"] == 11 and not old["terminal"]
    added = final["placements"] - old["placements"]
    clocks = {role: card["relay_ms"]["maximum"] for role, card in long["players"].items()}
    assert max(clocks.values()) < 200
    passed = added >= 12 and final["placements"] >= 23 and final["terminal"]
    return dict(results=results, extra_placements=added, replayed=replies, maximum_ms=clocks,
                accepted_samples=sum(item["accepted"] for item in samples), passed=passed)


def evaluate():
    build = read(HERE / "build.json")
    frozen = read(HERE / "rematch/registration.json")
    link = read(HERE / "registration.json")
    assert link["short"] == REGISTRATION and link["long"] == EXTENDED
    assert link["comment"] == f"https://github.com/lucronn/sdcp/issues/399#issuecomment-{link['seed']}"
    rematch = EARLIER["rematch"](build, REGISTRATION, HERE, PRIOR, PREVIOUS, first_disc=340)
    runs = positions(frozen, link["seed"])
    games = boards(frozen)
    return dict(notebook=build["notebook"], qualification=tests(build), earlier=EARLIER["baseline"](build, HERE, PRIOR),
                openings=EARLIER["starts"](frozen, HERE, PRIOR), rematch=rematch, positions=runs, discs=games,
                storage=EARLIER["storage"](REGISTRATION, HERE),
                passed=rematch["passed"] and runs["passed"] and games["passed"])


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Keep assertions enabled")
    print(json.dumps(evaluate(), indent=2, allow_nan=False))
