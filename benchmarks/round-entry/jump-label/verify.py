"""Recount the installed checks, opening variants, camera matches and jump receipts."""
from argparse import ArgumentParser
import json
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from runners import AFFECTED, BUILD, CANDIDATE, digest, read, tour


def qualify(study, root):
    previous = study / "contrast-checks"
    assert digest(previous / "build.json") == "785dbe3a2b2b6add3fbb35d9e2dc5e28f633a806805410132c76d1e96c533962"
    before = read(previous / "build.json")
    assert digest(root / "build.json") == BUILD
    build = read(root / "build.json")
    assert build["previous"] == before["notebook"] and build["notebook"] == CANDIDATE
    assert build["patches"] == before["patches"] | {"jump.patch": digest(HERE / "jump.patch")}
    files = build["files"]
    assert len(files) == 34 and files.keys() == before["files"].keys()
    assert [k for k in files if files[k] != before["files"][k]] == ["agent.py"]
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
    assert run_path(str(HERE / "check_jump.py"))["check_jump"](control["original"])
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
    return dict(notebook=CANDIDATE, checks=checks, earlier=earlier, prompts=prompts)


def layouts(study, root):
    registration = read(root / "registration.json")
    assert registration["manifest"] == BUILD and registration["cameras"] == tour.REGISTRATION
    seed = registration["seed"]
    assert registration["comment"] == f"https://github.com/lucronn/sdcp/issues/399#issuecomment-{seed}"
    before, after = (read(root / (name + ".json")) for name in ("prior", "new"))
    assert before["agent"] == read(study / "contrast-checks/build.json")["files"]["agent.py"]
    assert after["agent"] == read(root / "build.json")["files"]["agent.py"]
    assert after["seed"] == before["seed"] == seed
    import random
    rng = random.Random(seed)
    modes = ["play", "menu", "wrong", "prefix", "transient"]
    for i, pair in enumerate(zip(before["cases"], after["cases"], strict=True)):
        launch = [rng.randint(-74, 74), rng.randint(-5, 5)]
        moving = [rng.randint(-105, 105), rng.randint(-5, 5)]
        for row in pair:
            assert row["launch"] == launch and row["moving"] == moving
            assert row["quality"] == (55, 67, 79, 91)[i % 4] and list(row["outcomes"]) == modes
            for result in row["outcomes"].values():
                if result["jump"]:
                    assert result["started"] and result["released"] == 12 and result["active"] == 1
    results = {}
    for tag, report in (("r24", before), ("r25", after)):
        assert len(report["cases"]) == 24
        for mode in modes:
            rows = [case["outcomes"][mode] for case in report["cases"]]
            assert report["counts"][mode] == {k: sum(bool(row[k]) for row in rows) for k in rows[0]}
        missed = [index for index, row in enumerate(report["cases"], 1) if not row["outcomes"]["play"]["jump"]]
        negative = [case["outcomes"][mode] for mode in modes[1:] for case in report["cases"]]
        false = sum(bool(n["released"] or n["active"]) for n in negative)
        results[tag] = dict(starts=report["counts"]["play"]["started"], jumps=24 - len(missed),
                            missed_cases=missed, controls=len(negative), false_advances=false,
                            controls_started=sum(n["started"] for n in negative))
    return dict(seed=seed, **results)


def runners(study, root):
    comparison = study / "tour"
    assert digest(comparison / "registration.json") == tour.REGISTRATION
    groups = read(comparison / "registration.json")["sets"]
    assert {p.name for p in (root / "runners").iterdir()} == groups.keys() and len(groups) == 19
    games = {}
    losses = []
    attempts = []
    relays = []
    new_cameras = []
    for group in groups:
        directory = root / "runners" / group
        row = read(directory / "result.json")
        assert (row["registration"], row["candidate"], row["group"]) == (tour.REGISTRATION, CANDIDATE, group)
        original = comparison / "games" / group / "runner/result.json"
        assert digest(original) == row["comparison"]
        earlier = read(original)
        assert row["title"] == earlier["title"]
        pair = row["pictures"]
        assert pair["common_pictures"] == (pair["first_change"] or 596)
        prior = earlier["players"]["r24"]
        old, new = (row["players"][role] for role in ("r24", "r25"))
        assert all(old[k] == prior[k] for k in prior if k in old)
        for role, player in row["players"].items():
            probes = row["attempts"][role]
            last = probes[-1]
            assert last["change"] is None and last["turns"] == 149
            assert last["requests"] == player["ordered_requests"]
            assert sum(player["calls"].values()) == 149
            assert len(player["events"]) == player["score"] <= 8
            assert len({event["request"] for event in player["events"]}) == player["score"]
            for i, event in enumerate(player["events"], 1):
                assert player["entry_frame"] < event["request"] < event["receipt"]
                assert event["receipt"] <= event["effect"] <= event["frame"] <= 596
                assert event["score"] == i
            attempts.extend(probes)
            relays.append(player["relay_ms"]["maximum"])
        first = row["attempts"]["r25"][0]
        assert first["camera"] == prior["camera"] and (first["change"] or {}).get("frame") == pair["first_change"]
        if row["added"]:
            assert row["attempts"]["r25"][-1]["camera"] == "r25"
            camera = directory / "r25.tar.xz"
            assert digest(camera) == row["added"]["sha256"] and camera.stat().st_size == row["added"]["archive_bytes"]
            new_cameras.append(group)
        else:
            assert not pair["first_change"] and old == new and len(row["attempts"]["r25"]) == 1
        games[group] = dict(title=row["title"], r24=old["score"], r25=new["score"], first_change=pair["first_change"])
        if new["score"] < old["score"]:
            losses.append(group)
    assert AFFECTED in new_cameras and max(relays) < 200
    recovery = read(root / "runners" / AFFECTED / "result.json")
    transition = read(root / "transition.json")["original"]
    sight = read(root / "sight.json")
    assert sight["notebook"] == CANDIDATE and sight["decisions"] == transition["replies"]
    assert sight["released"] == transition["released"]
    change = recovery["attempts"]["r25"][0]["change"]
    if change and change["frame"] <= sight["motion"][-1]["frame"]:
        assert sight["decisions"][change["frame"] // 4 - 1] == change["actual"]
    for step in sight["motion"]:
        assert step["gap"] == step["obstacle"][0] - step["actor"][2] and step["width"] == 384
    events = recovery["players"]["r25"]["events"]
    if events and events[0]["request"] == sight["motion"][-1]["frame"]:
        assert [events[0]["tool"], events[0]["params"]] == sight["decisions"][-1]
    points = {r: sum(game[r] for game in games.values()) for r in ("r24", "r25")}
    return dict(games=games, points=points, maximum=8 * len(groups), losses=losses, new_cameras=new_cameras,
                decisions_per_player=len(groups) * 149, max_live_ms=max(relays),
                first_clear=events[0] if events else None,
                max_replay_ms=max(t["timing"]["max_ms"] for t in attempts),
                replay_overruns=sum(t["timing"]["at_least_200_ms"] for t in attempts))


def report(study, root, partial):
    qualification = qualify(study, root)
    if partial:
        return qualification
    variants = layouts(study, root)
    results = runners(study, root)
    game = results["games"][AFFECTED]
    targets = dict(layouts=variants["r25"]["jumps"] >= 20,
                   controls=variants["r25"]["false_advances"] == 0,
                   restored=game["r25"] == 8, no_losses=not results["losses"], live=results["max_live_ms"] < 200)
    return dict(**qualification, variants=variants, runners=results, targets=targets)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--study", type=lambda p: Path(p).resolve(), default=HERE.parent)
    parser.add_argument("--results", type=lambda p: Path(p).resolve(), default=HERE)
    parser.add_argument("--qualification", action="store_true")
    if not __debug__:
        parser.error("Enable assertions")
    args = parser.parse_args()
    print(json.dumps(report(args.study, args.results, args.qualification), indent=2, allow_nan=False))
