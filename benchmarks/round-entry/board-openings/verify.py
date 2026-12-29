"""Reconcile the packaged notebook, both old openings, new controls and all 114 scores."""
from argparse import ArgumentParser
import json
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from compare import BASE, BUILD, CANDIDATE, digest, read, tour
from probe import ENTER, WAIT
from variants import COUNT, target


def qualify(study, root):
    previous = study / "printed-zero"
    assert digest(previous / "build.json") == "477fa98ea4d3070c7192e96ffc0e7064cedb6247c8526b1f2b1b92b828b021b3"
    before = read(previous / "build.json")
    assert digest(root / "build.json") == BUILD
    build = read(root / "build.json")
    assert build["previous"] == before["notebook"] == BASE and build["notebook"] == CANDIDATE
    assert build["patches"] == before["patches"] | {"openings.patch": digest(HERE / "openings.patch")}
    files = build["files"]
    assert len(files) == 34 and files.keys() == before["files"].keys()
    assert {k for k in files if files[k] != before["files"][k]} == {"agent.py", "column_game.py"}
    assert read(root / "restore.json") == dict(notebook=CANDIDATE, clean=34, overwritten=34, packed=22)
    checks = run_path(str(study / "qualification.py"))["checks"](root, build)
    assert checks["upload_bytes"] <= 1048576 - 300 * 1024
    assert read(root / "serialization.json")["cells"] == 36
    focused = 0
    for test in sorted(previous.glob("*-tests.json")):
        receipt = read(root / test.name)
        assert receipt["tests"] == read(test)["tests"] and receipt.get("passed", receipt.get("successful"))
        assert receipt["modules"] and all(pin == files[k] for k, pin in receipt["modules"].items())
        focused += receipt["tests"]
    checks["focused"] = focused + checks.pop("new")
    checks.pop("road")
    assert checks["focused"] == 707
    control = read(root / "transition.json")
    assert control["agent"] == files["agent.py"] and control["reset"] and len(set(control["held_back"])) == 13
    assert run_path(str(study / "jump-label/check_jump.py"))["check_jump"](control["original"])
    checks["transition_controls"] = len(control["held_back"])
    checks["transition_reset"] = control["reset"]
    for filename in ("marked-retained.json", "pass-retained.json"):
        prior, new = (read(d / filename) for d in (previous, root))
        assert new["notebook"] == CANDIDATE and new["seed"] == prior["seed"]
        assert new["cases"] == prior["cases"] and len(new["native"]) == 8
        assert new["modules"] and all(files[k] == value for k, value in new["modules"].items())
        checks[Path(filename).stem] = len(new["cases"])
    inherited = run_path(str(study / "marked/verify.py"))
    earlier = inherited["baseline"](build, root, previous)
    plan = dict(books=dict(reference=build["previous"], trial=CANDIDATE),
                cases={name: None for name in tour.GAMES})
    prompts = inherited["starts"](plan, root, previous)
    clues = read(root / "new-clues.json")
    assert clues == read(previous / "new-clues.json")
    checks["clue_controls"] = sum(len(t["held_back"]) for t in clues["games"].values())
    assert checks["clue_controls"] == 16
    old, new, tests = [read(root / name) for name in ("previous.json", "current.json", "controls.json")]
    assert new["modules"] == tests["modules"] == {name: files[name] for name in new["modules"]}
    assert old["modules"] == {name: before["files"][name] for name in new["modules"]}
    assert set(new["modules"]) == {"agent.py", "column_game.py", "minefield.py"}
    for game in ("columns", "field"):
        assert old[game]["images"] == new[game]["images"]
        assert all(len(frames) == 4 for frames in new[game]["images"])
    original, current = old["columns"], new["columns"]
    assert not original["command"] and original["actions"] == [WAIT] * 4
    assert original["space"] == len(original["space_boxes"]) == 27
    assert current["space"] == len(current["space_boxes"]) == 0
    assert all(0 <= l < r <= 640 and 0 <= t < b <= 400 for l, t, r, b in original["space_boxes"])
    assert original["selected"] == original["edge"] != original["faces"] == current["selected"]
    assert current["actions"] == [ENTER] and current["after_key"][:2] == [ENTER, WAIT]
    assert current["after_key"][2][0] == "click" and current["accepted"] == 5
    field = new["field"]
    assert old["field"]["actions"] == [ENTER, WAIT, WAIT, WAIT]
    assert field["actions"][:3] == [ENTER, WAIT, WAIT] and field["actions"][3][0] == "click"
    assert field["accepted"] == 5 and field["board_frames"] == 8
    assert (field["changed_pixels"], field["preview_changes"]) == (3695, 103360)
    assert field["moving"][2] < field["board"][0] and field["board_hash"] == old["field"]["board_hash"]
    slots = tests["columns"]
    assert len(slots["drops"]) == 6 and all(p == current["after_key"][2][1] for p in slots["drops"])
    checks["column_controls"] = sum(len(slots[k]) for k in ("blocked", "manual", "faults"))
    assert checks["column_controls"] == 20
    assert slots["finishes"] == {a: {b: a == b for b in ("win", "loss", "draw")} for a in ("win", "loss", "draw")}
    assert tests["field"]["actions"] == field["actions"]
    assert all(tests["field"][k] for k in ("reset", "gap", "pending"))
    checks["field_controls"] = len(set(tests["field"]["held_back"]))
    assert checks["field_controls"] == 39
    timing = read(root / "timing.json")
    assert timing["notebook"] == CANDIDATE
    for label, name in (("history", "history"), ("audit", "audit"), ("starters", "stock-comparison")):
        runs = timing[label]
        assert runs[-1]["passed"] and runs[-1]["sha256"] == digest(root / (name + ".json"))
        assert all(not run["passed"] for run in runs[:-1])
    assert all(row["matches"] == 6109 for row in timing["history"])
    assert all(row["matches"] == earlier["earlier_traces"] for row in timing["audit"])
    return dict(notebook=CANDIDATE, checks=checks, earlier=earlier, prompts=prompts)


def variations(root):
    report = read(root / "registration.json")
    assert report["comment"] == "https://github.com/lucronn/sdcp/issues/399#issuecomment-" + str(report["seed"])
    assert report["manifest"] == BUILD and report["cameras"] == tour.REGISTRATION
    assert report["renderer"] == digest(HERE / "variants.py")
    assert report["comparison"] == digest(HERE / "compare.py")
    assert report["helpers"] == {name: digest(HERE / name) for name in ("checks.py", "probe.py")}
    cases = {}
    for role, action in (("r26", "previous"), ("r27", "current")):
        pins = read(root / (action + ".json"))["modules"]
        data = read(root / (role + "-variants.json"))
        assert data["modules"] == {name: pins[name] for name in ("agent.py", "column_game.py")}
        assert data["seed"] == report["seed"]
        cases[role] = data["cases"]
    result = {}
    for game, constraints in (("columns", ["falling", "key", "wait"]), ("field", ["board", "key", "missing_delivery"])):
        before, after = (cases[role][game] for role in ("r26", "r27"))
        assert len(before) == len(after) == COUNT == 24
        assert len({row["images"] for row in after}) == COUNT
        for left, right in zip(before, after, strict=True):
            assert left["images"] == right["images"] and left["parameters"] == right["parameters"]
        result[game] = {}
        for role, rows in (("r26", before), ("r27", after)):
            missed, false = [], []
            for i, row in enumerate(rows):
                assert row["controls"] == constraints
                assert target(game, row["parameters"], row["actions"]) == row["correct"]
                if not row["correct"]:
                    missed.append(i)
                false.extend([i, k] for k in row["false_inputs"])
            result[game][role] = dict(correct=COUNT-len(missed), trials=COUNT,
                                      missed=missed, controls=COUNT*len(constraints), false=false)
    return result


def predecessor(study, group, game, row):
    path = study / "tour/games" / group / game / "result.json"
    base = read(path)
    assert base["title"] == row["title"] and base["registration"] == tour.REGISTRATION
    prior = base["players"]["r24"]
    camera = prior["camera"]
    updates = {"runner": ("jump-label/runners", "r25"), "field": ("printed-zero/fields", "r26")}
    if game in updates:
        folder, role = updates[game]
        report = study / folder / group / "result.json"
        patch = read(report)
        assert patch["comparison"] == digest(path) and patch["registration"] == tour.REGISTRATION
        assert patch["title"] == row["title"] and patch["group"] == group
        if patch["added"]:
            path, camera = report, role
        prior = patch["players"][role]
    assert row["source"] == digest(path)
    old = row["players"]["r26"]
    for field in ("score", "entry_frame", "first_point_frame", "calls", "ordered_requests"):
        assert old[field] == prior[field]
    return camera


def check_result(study, root, group, game):
    directory = root / "games" / group / game
    row = read(directory / "result.json")
    assert (row["group"], row["game"]) == (group, game)
    assert (row["registration"], row["baseline"], row["candidate"]) == (tour.REGISTRATION, BASE, CANDIDATE)
    camera = predecessor(study, group, game, row)
    players, attempts = row["players"], row["attempts"]
    assert set(players) == set(attempts) == {"r26", "r27"}
    assert len(attempts["r26"]) == 1
    first = attempts["r27"][0]
    assert attempts["r26"][0]["camera"] == first["camera"] == camera
    for role, result in players.items():
        last = attempts[role][-1]
        assert last["turns"] == 149 and last["change"] is None
        assert last["requests"] == result["ordered_requests"]
        assert sum(result["calls"].values()) == 149 and 0 <= result["score"] <= 8
        assert bool(result["score"]) == bool(result["first_point_frame"])
        assert result["relay_ms"]["maximum"] < 200
    change = (first["change"] or {}).get("frame")
    assert row["pictures"] == dict(first_change=change, common_pictures=change or 596)
    old, new = players["r26"], players["r27"]
    if row["added"]:
        assert {f.name for f in directory.iterdir()} == {"r27.tar.xz", "result.json"}
        assert len(attempts["r27"]) == 2 and attempts["r27"][-1]["camera"] == "r27"
        assert change == first["turns"] * 4 and first["change"]["expected"] != first["change"]["actual"]
        archive = directory / "r27.tar.xz"
        assert digest(archive) == row["added"]["sha256"]
        assert archive.stat().st_size == row["added"]["archive_bytes"]
        assert len(new["events"]) == new["score"]
        if new["events"]:
            assert new["events"][0]["frame"] == new["first_point_frame"]
        for score, event in enumerate(new["events"], 1):
            assert event["score"] == score
            assert new["entry_frame"] < event["request"] < event["receipt"]
            assert event["receipt"] <= event["effect"] <= event["frame"] <= 596
    else:
        assert {f.name for f in directory.iterdir()} == {"result.json"}
        assert old == new and len(attempts["r27"]) == 1 and change is None
    return row


def tour_results(study, root):
    register = study / "tour/registration.json"
    assert digest(register) == tour.REGISTRATION
    groups = read(register)["sets"]
    assert {p.name for p in (root / "games").iterdir()} == groups.keys() and len(groups) == 19
    rows = {}
    for group in groups:
        assert {p.name for p in (root / "games" / group).iterdir()} == set(tour.GAMES)
        for game in tour.GAMES:
            rows[group + "/" + game] = check_result(study, root, group, game)
    assert len(rows) == 114
    roles = ("r26", "r27")
    totals = {}
    for role in roles:
        players = [r["players"][role] for r in rows.values()]
        scores = [p["score"] for p in players]
        totals[role] = dict(points=sum(scores), scored=sum(bool(n) for n in scores), capped=scores.count(8),
                            by_game={g: sum(r["players"][role]["score"] for r in rows.values()
                                            if r["game"] == g) for g in tour.GAMES})
    assert (totals["r26"]["points"], totals["r26"]["scored"], totals["r26"]["capped"]) == (738, 112, 74)
    max_live = max(p["relay_ms"]["maximum"] for row in rows.values() for p in row["players"].values())
    attempts = [a for row in rows.values() for probes in row["attempts"].values() for a in probes]
    comparisons = {}
    losses = []
    for key, row in rows.items():
        old, new = [row["players"][role] for role in roles]
        if new["score"] < old["score"]:
            losses.append(key)
        if row["added"]:
            comparisons[key] = dict(title=row["title"], r26=old["score"], r27=new["score"],
                                    first_change=row["pictures"]["first_change"],
                                    first_point=new["first_point_frame"], calls=new["calls"],
                                    max_live_ms=new["relay_ms"]["maximum"])
    controls = read(root / "current.json")
    recordings = read(root / "readings.json")
    before, banner, next_board, last = recordings["columns"]["samples"]
    assert [s["frame"] for s in (before, banner, next_board, last)] == [120, 136, 164, 596]
    assert before["filled"] == before["confirmed"] == banner["confirmed"] == 10
    assert banner["stationary"] and banner["filled"] == 9 and banner["missing"] == [[3, 2], [3, 3]]
    for sample in (next_board, last):
        assert sample["stationary"] and not sample["filled"] and sample["finish"] is None
    first, last = recordings["field"]["samples"]
    assert (first["frame"], last["frame"]) == (24, 596)
    for sample in (first, last):
        assert sample["isolated_digit"] == 1 and sample["border_contrast"] == [11, 11, 12, 10]
        assert sample["pending"] == 0 and sample["tile"] is None and not sample["accepted_board"]
    for key, first_move in (("followup/columns", controls["columns"]["after_key"][2]),
                            ("crossed/field", controls["field"]["actions"][3])):
        row = rows[key]
        player = row["players"]["r27"]
        assert row["players"]["r26"]["score"] == 0
        if player["score"]:
            assert player["launch_request"] == 4 and player["launch_receipt"] == 8
            assert len({event["request"] for event in player["events"]}) == player["score"]
            event = player["events"][0]
            assert [event["tool"], event["params"]] == first_move
            assert event["request"] == (12 if row["game"] == "columns" else 16)
            trace = recordings[row["game"]]
            keypress = trace["start"]
            assert keypress["action"] == ENTER
            assert keypress["request"] == player["launch_request"] < keypress["applied"]
            assert keypress["applied"] <= keypress["receipt"] == player["launch_receipt"]
            for move, event in zip(trace["points"], player["events"], strict=True):
                assert move["action"] == [event["tool"], event["params"]]
                assert move["request"] == event["request"] < move["applied"]
                assert move["applied"] <= move["receipt"] == event["receipt"]
                assert move["visible"] == event["frame"] and move["relay_ms"] < 200
            assert len(trace["photos"]) == 4 + int(player["score"] > 1)
            for name, picture in trace["photos"].items():
                assert digest(root / "photos" / name) == picture["sha256"]
    return dict(totals=totals, maximum=8 * len(rows), changes=comparisons, losses=losses,
                games=len(rows), decisions_per_player=len(rows) * 149,
                max_live_ms=max_live, max_replay_ms=max(a["timing"]["max_ms"] for a in attempts),
                replay_overruns=sum(a["timing"]["at_least_200_ms"] for a in attempts))


def report(study, root, checks_only):
    qualification = qualify(study, root)
    if checks_only:
        return qualification
    cases = variations(root)
    results = tour_results(study, root)
    changes = results["changes"]
    targets = dict(variants=all(game["r27"]["correct"] >= 18 for game in cases.values()),
                   controls=all(not game["r27"]["false"] for game in cases.values()),
                   drops=changes.get("followup/columns", {}).get("r27", 0) >= 4,
                   reveal=changes.get("crossed/field", {}).get("r27", 0) >= 1,
                   no_losses=not results["losses"], live=results["max_live_ms"] < 200)
    return dict(**qualification, variants=cases, tour=results, targets=targets)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--study", type=lambda p: Path(p).resolve(), default=HERE.parent)
    parser.add_argument("--root", type=lambda p: Path(p).resolve(), default=HERE)
    parser.add_argument("--checks-only", action="store_true")
    if not __debug__:
        parser.error("Enable assertions")
    args = parser.parse_args()
    print(json.dumps(report(args.study, args.root, args.checks_only), indent=2, allow_nan=False))
