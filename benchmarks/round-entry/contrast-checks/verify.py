"""Recount the legal placements, including the original 18-move stall."""
from contextlib import redirect_stdout
import json
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
PRIOR = STUDY / "passes"
MARKED = STUDY / "marked"
EARLIER = run_path(str(MARKED / "verify.py"))
digest, read = EARLIER["digest"], EARLIER["read"]
SCORES = run_path(str(HERE / "scores.py"))
MOVES = run_path(str(STUDY.parent / "disc-placement/assess.py"))["moves"]
PREVIOUS = "b7b4f45fc4fc15e759e5d9114239b6aa48b615433f8c20cf417e242de8676554"
PLAYER = "8a6f43e445b5d8fef58fec74dbe6abd438ed731fa2e6b65c8b520d83549ba072"
REGISTRATION = "1f75ddac575aa168c881094bd5fbb0e9b0959f72df3ea0d3a73b7b232a6d6cf6"
EXTENDED = "9005e82838dadb3fd840d3bc230ca3b2792900535e06f1fabc61d98d54a19c54"


def tests(build):
    before = read(PRIOR / "build.json")
    assert digest(PRIOR / "build.json") == "28e5f944383fbf5e8eface706f1c4b25ab9e758d2437cac86e3f23a592bceb5b"
    assert build["previous"] == before["notebook"]
    assert build["notebook"] == PLAYER and build["parent"] == before["parent"]
    assert build["patches"] == before["patches"] | {"contrast.patch": digest(HERE / "contrast.patch")}
    modules = build["files"]
    assert len(modules) == 34 and modules.keys() == before["files"].keys()
    assert {name for name in modules if modules[name] != before["files"][name]} == {"disc_board.py"}
    checks = run_path(str(STUDY / "qualification.py"))["checks"](HERE, build)
    assert read(HERE / "restore.json") == dict(notebook=PLAYER, clean=34, overwritten=34, packed=22)
    assert checks["upload_bytes"] <= 1048576 - 300 * 1024
    assert read(HERE / "serialization.json")["cells"] == 36
    suites = {p.name: read(p)["tests"] for p in PRIOR.glob("*-tests.json")}
    assert len(suites) == 81 and sum(suites.values()) == 664
    suites["sample-tests.json"] = 10
    for name, count in suites.items():
        case = read(HERE / name)
        assert case["tests"] == count and case.get("successful", case.get("passed")), name
        assert case["modules"] and all(modules[k] == pin for k, pin in case["modules"].items()), name
    checks["focused"] = sum(suites.values()) + checks.pop("new")
    checks.pop("road")
    assert checks["focused"] == 707
    sample = read(HERE / "sample-tests.json")
    assert sample["original"] == digest(PRIOR / "full/results.json")
    assert sample["matched"] == 89 and sample["frame"] == 360 and len(sample["legal"]) == 12
    assert sample["reply"][0] == "click"
    original = read(MARKED / "current-cases.json")
    marked = read(HERE / "marked-retained.json")
    assert marked["notebook"] == PLAYER and marked["modules"] == modules and len(marked["native"]) == 8
    assert marked["seed"] == original["seed"] and marked["cases"] == original["cases"]
    previous = read(PRIOR / "current-cases.json")
    new = read(HERE / "pass-retained.json")
    for report, receipt in ((previous, before), (new, build)):
        assert report["notebook"] == receipt["notebook"] and len(report["native"]) == 8
        assert report["modules"] == {k: receipt["files"][k] for k in ("agent.py", "disc_board.py")}
    retained = SCORES["positions"](previous, new, MOVES)
    assert retained["passed"] and not retained["lost"]
    return dict(checks, marked_retained=len(marked["cases"]), previous_passes=retained)


def check_plan(frozen, plan):
    assert digest(HERE / "full/plan.json") == EXTENDED
    assert plan["registration"] == REGISTRATION == digest(HERE / "rematch/registration.json")
    assert plan["case"] == dict(frozen["cases"]["discs"], seconds=45)
    assert plan["prior"] == digest(PRIOR / "full/results.json") == "91245bce377d33041d50f6d460b072572561239b8258cb5c27d9f147f8c22e6e"
    assert plan["rules"] == digest(STUDY.parent / "disc-placement/assess.py")
    assert plan["seed"] == "issue 399 registration comment ID"
    assert plan["positions"] == dict(cases=24, each_side=12, minimum=23, adverse=96, false_clicks=0, illegal=0)
    assert plan["games"] == dict(count=16, each_side=8, minimum_finished=12, illegal=0, lost=0,
                                 seed="{seed}:game:{zero-based index}", gain_if_control_stalls=True)
    assert plan["short"] == dict(minimum=41, regressions=0)
    assert plan["match"] == dict(minimum_placements=23, terminal=True, first_difference=360, deadline_ms=200)
    for key, path in (("checks", HERE), ("earlier", STUDY)):
        assert all(digest(path / file) == signature for file, signature in plan[key].items())
    assert set(plan["books"]) == {"reference", "trial"}
    assert all(plan["books"][k] == frozen["books"][k] for k in plan["books"])


def boards(frozen, plan):
    short = read(HERE / "rematch/results.json")["games"]["discs"]
    long = read(HERE / "full/results.json")
    prior = read(PRIOR / "full/results.json")
    assert long["case"] == plan["case"] == prior["case"] and long["plan"] == EXTENDED
    assert long["players"]["reference"] == prior["players"]["trial"]
    assert long["first_difference"] == long["matched_pictures"] == 360
    assert len({card["browser"] for card in long["players"].values()}) == 1
    replies = EARLIER["full_replays"](frozen, long, HERE)
    restore = run_path(str(MARKED / "cameras.py"))["restore"]
    prepare = run_path(str(HERE / "prepare.py"))["prepare"]
    judge = run_path(str(MARKED / "whole.py"))
    pixels = run_path(str(HERE / "pixels.py"))["sample"]
    sample = read(HERE / "sample-tests.json")
    with TemporaryDirectory() as temp:
        root = Path(temp)
        lab = root / "rematch"
        with redirect_stdout(None):
            prepare(STUDY.parent, HERE / "build.json", lab)
        assert digest(lab / "archive.py") == frozen["files"]["archive.py"]
        restore(STUDY, run_path(str(lab / "archive.py")), HERE, root, ("discs",))
        results = {}
        for seconds, folder, game in ((30, lab, short), (45, root / "full", long)):
            pair = judge["assess"](folder, STUDY.parent, game)
            assert pair == (read(HERE / "boards.json") if seconds == 30 else long["boards"])
            records = [folder / ("pairs/discs-" + role) for role in ("reference", "trial")]
            old, new = [read(path / "pictures.json") for path in records]
            assert [r["recent"] for r in old[:90]] == [r["recent"] for r in new[:90]]
            action = json.loads((records[1] / "turns.jsonl").read_bytes().splitlines()[89])
            assert action["frame"] == 360 and [action["tool"], action["params"]] == sample["reply"]
            observed = pixels(records[1], read(PRIOR / "last-move.json"))
            assert observed == read(HERE / "pixels.json")
            ref, trial = pair["reference"], pair["trial"]
            assert (ref["black"], ref["white"], ref["placements"]) == (13, 26, 18)
            assert len(ref["legal"]["B"]) == 12 and ref["last_change"] == 360 and not ref["terminal"]
            prefix = ref["history"]
            assert trial["history"][:len(prefix)] == prefix
            move = trial["history"][len(prefix)]
            assert move["request"] == 360 and move["receipt"] == 364 and move["square"] in ref["legal"]["B"]
            assert move["square"] == judge["name"](judge["square"](action["params"]))
            search = sample["search"]
            assert (search["budget"], search["nodes"], search["completed_depth"]) == (450000, 450000, 9)
            assert search["square"] == move["square"] and search["position"] == move["position"]
            assert sample["legal"] == ref["legal"]["B"]
            last = prefix[-1]["position"]
            flipped = [judge["name"](i) for i, piece in enumerate(last) if piece == "W" and move["position"][i] == "B"]
            assert flipped == search["flips"] and len(flipped) == 6
            results[str(seconds)] = {role: {k: v for k, v in board.items() if k != "history"}
                                     for role, board in pair.items()}
    final = results["45"]["trial"]
    clocks = {role: card["relay_ms"]["maximum"] for role, card in long["players"].items()}
    assert max(clocks.values()) < 200
    passed = final["placements"] >= 23 and final["terminal"] and not final["pending"]
    return dict(results=results, replayed=replies, maximum_ms=clocks, extra_placements=final["placements"] - 18,
                first_accepted=observed["first_accepted"], extra_accepted=len(observed["extra"]), passed=passed)


def evaluate():
    build = read(HERE / "build.json")
    frozen = read(HERE / "rematch/registration.json")
    link = read(HERE / "registration.json")
    assert link["short"] == REGISTRATION and link["long"] == EXTENDED
    assert link["comment"] == f"https://github.com/lucronn/sdcp/issues/399#issuecomment-{link['seed']}"
    plan = read(HERE / "full/plan.json")
    check_plan(frozen, plan)
    rematch = EARLIER["rematch"](build, REGISTRATION, HERE, PRIOR, PREVIOUS, first_disc=360)
    passes, games = SCORES["compare"](HERE, frozen, link["seed"], read, MOVES)
    inspect = run_path(str(HERE / "pixels.py"))["misses"]
    games["misses"] = inspect(read(HERE / "current-games.json"), SCORES["REFEREE"]["render"])
    discs = boards(frozen, plan)
    for key in ("previous", "current"):
        games[key].pop("games")
    scores = rematch["scores"]
    no_losses = all(scores["trial"][k] >= n for k, n in scores["reference"].items())
    passed = no_losses and all(item["passed"] for item in (rematch, passes, games, discs))
    return dict(notebook=build["notebook"], qualification=tests(build), earlier=EARLIER["baseline"](build, HERE, PRIOR),
                openings=EARLIER["starts"](frozen, HERE, PRIOR), rematch=rematch, positions=passes, games=games,
                discs=discs, storage=EARLIER["storage"](REGISTRATION, HERE), passed=passed)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Keep assertions enabled")
    print(json.dumps(evaluate(), indent=2, allow_nan=False))
