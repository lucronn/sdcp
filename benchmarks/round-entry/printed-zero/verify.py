"""Recount the installed checks, printed clues, camera matches and safe reveals."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from fields import AFFECTED, BASE, BUILD, CANDIDATE, digest, read, tour
from check_zero import NEGATIVES
from render import CASES, LABELS


def qualify(study, root):
    previous = study / "jump-label"
    assert digest(previous / "build.json") == "5312a7fe12f87eb5f0ccab06ace6d9a2e5f9a48a7710e0106647886de3d5f3b7"
    before = read(previous / "build.json")
    assert digest(root / "build.json") == BUILD
    build = read(root / "build.json")
    assert build["previous"] == before["notebook"] == BASE and build["notebook"] == CANDIDATE
    assert build["patches"] == before["patches"] | {"printed-zero.patch": digest(HERE / "printed-zero.patch")}
    files = build["files"]
    assert len(files) == 34 and files.keys() == before["files"].keys()
    assert [k for k in files if files[k] != before["files"][k]] == ["minefield.py"]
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
    assert run_path(str(previous / "check_jump.py"))["check_jump"](control["original"])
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
    old, new = (read(root / name) for name in ("old-clues.json", "new-clues.json"))
    assert old["minefield"] == before["files"]["minefield.py"] and new["minefield"] == files["minefield.py"]
    assert new["cache"]["0"] == 0 and old["cache"]["0"] != 0
    assert all(new["cache"][str(i)] == i for i in range(1, 9))
    assert new["cache"]["gap"] != 0 and new["cache"]["clipped"] != 0
    for group in AFFECTED:
        a, b = (row["games"][group] for row in (old, new))
        assert a["pictures"] == b["pictures"] and a["actions"][:-1] == b["actions"][:-1]
        assert a["clue"] == 6 and not a["safe"] and a["actions"][-1] == ["skip", {}]
        assert a["accepted"] == b["accepted"] and 16 < b["accepted"] <= 20
        assert b["clue"] == 0 and b["safe"] == [1, b["width"], b["width"] + 1]
        assert b["actions"][-1] == ["click", b["next"]] and b["pending"] == 1
        assert a["held_back"] == b["held_back"] == list(NEGATIVES) and a["reset"] and b["reset"]
    checks["clue_controls"] = len(AFFECTED) * len(NEGATIVES)
    return dict(notebook=CANDIDATE, checks=checks, earlier=earlier, prompts=prompts)


def variants(study, root):
    registration = read(root / "registration.json")
    seed = registration["seed"]
    assert registration["comment"] == f"https://github.com/lucronn/sdcp/issues/399#issuecomment-{seed}"
    assert registration["manifest"] == BUILD and registration["cameras"] == tour.REGISTRATION
    assert registration["renderer"] == digest(HERE / "render.py")
    assert registration["comparison"] == digest(HERE / "fields.py")
    fingerprints = set()
    totals = {}
    for role, release in (("r25", study / "jump-label"), ("r26", root)):
        log = read(root / (role + "-digits.json"))
        assert log["seed"] == seed and log["labels"] == LABELS
        files = read(release / "build.json")["files"]
        assert log["modules"] == {key: files[key] for key in ("agent.py", "minefield.py", "numbered_tile_fonts.py")}
        assert len(log["readings"]) == CASES >= 100
        fingerprints.add(log["images"])
        counts = {label: Counter() for label in LABELS}
        missed, false_zero = [], []
        for index, readings in enumerate(log["readings"]):
            for label, actual in zip(LABELS, readings, strict=True):
                counts[label][str(actual)] += 1
                if label == "0" and actual != 0:
                    missed.append([index, actual])
                if label not in ("0", "blank") and actual == 0:
                    false_zero.append([index, label])
        assert log["counts"] == counts
        totals[role] = dict(zeros=CASES - len(missed), missed=missed, false_zero=false_zero,
                            correct_nonzero=sum(counts[str(i)][str(i)] for i in range(1, 9)),
                            blanks=counts["blank"]["0"])
    assert len(fingerprints) == 1
    return dict(printed=CASES, controls=CASES * (len(LABELS) - 2),
                blanks=CASES, images=fingerprints.pop(), **totals)


def reveals(root, group, result):
    record = read(root / "readings.json")
    assert record["notebook"] == CANDIDATE
    game = record["games"][group]
    corner = game["corner"]
    assert corner["jpeg"] == result["photos"]["clue"]
    samples = corner["thresholds"]
    assert [s["threshold"] for s in samples] == [36, 46, 56]
    assert all(s["closed"] and 2 * s["hole"] >= s["height"] for s in samples)
    assert sum(s["digit"] == 0 for s in samples) >= 2
    player = result["players"]["r26"]
    actions = game["clicks"]
    assert actions[0]["cell"] == 0 and actions[0]["value"] == 0
    assert len(actions) == len({m["cell"] for m in actions}) == player["calls"]["click"]
    for current, following in zip(actions, actions[1:]):
        assert current["request"] < current["receipt"] <= current["read"] < following["request"]
        assert following["cell"] in following["safe"]
    assert all(m["receipt"] == m["request"] + 4 and m["receipt"] <= m["read"] <= 596 for m in actions)
    assert all(0 <= m["value"] <= 8 and 0 <= m["relay_ms"] < 200 for m in actions)
    assert game["confirmed"] == game["last_board"]["read"] == len(actions)
    assert game["forced"] == len(actions) - 1
    for event, move in zip(player["events"], actions[:player["score"]], strict=True):
        assert (event["request"], event["receipt"]) == (move["request"], move["receipt"])
        assert event["params"] == {"x": move["x"], "y": move["y"]}
        assert event["frame"] <= move["read"]
    return dict(revealed=len(actions), after_opening=game["forced"], last_read=actions[-1]["read"],
                first_followup_ms=actions[1]["relay_ms"], max_live_ms=player["relay_ms"]["maximum"])


def fields(study, root):
    comparison = study / "tour"
    assert digest(comparison / "registration.json") == tour.REGISTRATION
    groups = read(comparison / "registration.json")["sets"]
    assert {p.name for p in (root / "fields").iterdir()} == groups.keys() and len(groups) == 19
    games = {}
    losses = []
    attempts = []
    relays = []
    new_cameras = []
    changed = {}
    for group in groups:
        directory = root / "fields" / group
        row = read(directory / "result.json")
        assert row["baseline"] == BASE
        assert (row["registration"], row["candidate"], row["group"]) == (tour.REGISTRATION, CANDIDATE, group)
        original = comparison / "games" / group / "field/result.json"
        assert digest(original) == row["comparison"]
        earlier = read(original)
        assert row["title"] == earlier["title"]
        pair = row["pictures"]
        assert pair["common_pictures"] == (pair["first_change"] or 596)
        prior = earlier["players"]["r24"]
        old, new = (row["players"][role] for role in ("r25", "r26"))
        assert all(old[k] == prior[k] for k in prior if k in old)
        for role, player in row["players"].items():
            probes = row["attempts"][role]
            last = probes[-1]
            assert last["change"] is None and last["turns"] == 149
            assert last["requests"] == player["ordered_requests"]
            assert set(event["tool"] for event in player["events"]) <= {"click"}
            assert sum(player["calls"].values()) == 149
            assert len(player["events"]) == player["score"] <= 8
            assert len({event["request"] for event in player["events"]}) == player["score"]
            for i, event in enumerate(player["events"], 1):
                assert player["entry_frame"] < event["request"] < event["receipt"]
                assert event["receipt"] <= event["effect"] <= event["frame"] <= 596
                assert event["score"] == i
            attempts.extend(probes)
            relays.append(player["relay_ms"]["maximum"])
        first = row["attempts"]["r26"][0]
        assert first["camera"] == prior["camera"] and (first["change"] or {}).get("frame") == pair["first_change"]
        if row["added"]:
            assert row["attempts"]["r26"][-1]["camera"] == "r26"
            camera = directory / "r26.tar.xz"
            assert digest(camera) == row["added"]["sha256"] and camera.stat().st_size == row["added"]["archive_bytes"]
            new_cameras.append(group)
        else:
            assert not pair["first_change"] and old == new and len(row["attempts"]["r26"]) == 1
        if group in AFFECTED:
            changed[group] = reveals(root, group, row)
            observed = read(root / "new-clues.json")["games"][group]
            assert row["photos"]["clue"] == observed["pictures"]["28"]
            assert set(row["photos"]) == {"r25", "r26", "clue"}
            for name, pin in row["photos"].items():
                assert digest(directory / (name + ".jpg")) == pin
            assert pair["first_change"] == 28 and first["change"]["actual"] == observed["actions"][-1]
            assert old["score"] == 1
            if new["score"] >= 2:
                event = new["events"][1]
                assert event["request"] == 28 and event["params"] == observed["next"]
        games[group] = dict(title=row["title"], r25=old["score"], r26=new["score"],
                            first_change=pair["first_change"], clicks=new["calls"].get("click", 0))
        if new["score"] < old["score"]:
            losses.append(group)
    assert set(AFFECTED) <= set(new_cameras) and max(relays) < 200
    points = {role: sum(game[role] for game in games.values()) for role in ("r25", "r26")}
    assert points["r25"] == 31
    return dict(games=games, points=points, maximum=8 * len(groups), losses=losses, new_cameras=new_cameras,
                details=changed,
                decisions_per_player=len(groups) * 149, max_live_ms=max(relays),
                max_replay_ms=max(t["timing"]["max_ms"] for t in attempts),
                replay_overruns=sum(t["timing"]["at_least_200_ms"] for t in attempts))


def report(study, root, partial):
    qualification = qualify(study, root)
    if partial:
        return qualification
    digits = variants(study, root)
    results = fields(study, root)
    targets = dict(printed=5 * digits["r26"]["zeros"] >= 4 * digits["printed"],
                   controls=not digits["r26"]["false_zero"],
                   reveals=all(results["games"][key]["r26"] >= 4 for key in AFFECTED),
                   no_losses=not results["losses"], live=results["max_live_ms"] < 200)
    return dict(**qualification, digits=digits, fields=results, targets=targets)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--study", type=lambda p: Path(p).resolve(), default=HERE.parent)
    parser.add_argument("--results", type=lambda p: Path(p).resolve(), default=HERE)
    parser.add_argument("--qualification", action="store_true")
    if not __debug__:
        parser.error("Enable assertions")
    args = parser.parse_args()
    print(json.dumps(report(args.study, args.results, args.qualification), indent=2, allow_nan=False))
