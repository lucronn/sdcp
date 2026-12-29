"""Recount verified road scores and check that every report belongs to the frozen players."""
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path
import json
import sys


setup = run_path(str(Path(__file__).with_name("prepare.py")))
read, digest = setup["read"], setup["digest"]


def comparison(root, group, pin, build):
    folder = root / group
    assert digest(folder / "registration.json") == pin
    registration = read(folder / "registration.json")
    assert registration["books"] == dict(parent=setup["RANKED"], trial=build["notebook"])
    build_folder = folder if group == "followup" else root
    assert registration["series"]["build"] == digest(build_folder / "build.json")
    assert registration["agents"]["trial"] == build["files"]
    assert digest(folder / "controls.json") == registration["controls"]
    controls = read(folder / "controls.json")
    results = read(folder / "results.json")
    names = setup["GROUPS"]["transfer" if group == "followup" else group]
    assert tuple(results["games"]) == tuple(controls["verified"]) == names
    assert results["registration"] == pin and controls["cases"] == registration["cases"]
    assert results["totals"] == dict(steps=298 * len(names), pictures=1192 * len(names), receipts=296 * len(names))
    replays = {}
    for role, notebook in registration["books"].items():
        replay = read(folder / f"{role}-replay.json")
        assert replay["registration"] == pin and replay["role"] == role and replay["notebook"] == notebook
        assert replay["modules"] == registration["agents"][role]
        assert replay["matching_actions"] == replay["calls"] == 149 * len(names)
        replays[role] = replay["games"]
    games = {}
    for name in names:
        control = controls["observations"][name]
        assert control["score"] > 0 and control["steps"] == 29
        case = registration["cases"][name]
        pair = results["games"][name]
        assert pair["matched_pictures"] == (pair["first_difference"] or 596)
        outcomes = {}
        for role, notebook in registration["books"].items():
            card = pair["players"][role]
            replay = replays[role][name]
            assert card["notebook"] == notebook and card["agent"] == registration["agents"][role]["agent.py"]
            assert card["seed"] == replay["seed"] == case["seed"]
            assert replay["ordered_requests"] == card["ordered_requests"]
            assert replay["controls"] == card["calls"] and sum(card["calls"].values()) == 149
            assert all(card["evidence"][key] == value for key, value in replay["evidence"].items())
            assert card["steps"] == replay["matching_actions"] == 149
            assert card["receipts"] == replay["receipts"] == 148
            assert card["pictures"] == replay["verified_pictures"] == 596
            assert 0 <= card["relay_ms"]["maximum"] < 200
            events = card["events"]
            score = card["score"]
            assert 0 <= score <= 8 and [e["score"] for e in events] == list(range(1, score + 1))
            assert all(a["frame"] < b["frame"] for a, b in zip(events, events[1:]))
            assert card["active"] == 149 - card["calls"].get("skip", 0)
            outcomes[role] = dict(score=score, inputs=card["active"], max_ms=card["relay_ms"]["maximum"],
                                  finish_s=events[-1]["frame"] / 20 if score == 8 else None)
        games[name] = outcomes
    return games


def retention(root, build):
    history, puzzles = read(root / "history.json"), read(root / "retention.json")
    tests, roads = read(root / "tests.json"), read(root / "traffic-tests.json")
    previous = read(root / "regressions.json")
    stock = read(root / "stock-comparison.json")
    assert build["notebook"] == tests["notebook"] == tests["normal_rebuild"]
    assert history["notebook"] == puzzles["notebook"] == stock["runs"]["challenger"]["notebook"] == build["notebook"]
    assert roads["modules"] == {k: build["files"][k] for k in ("agent.py", "moving_lanes.py")}
    assert all(previous["sha256"]["modules/" + k] == v for k, v in build["files"].items())
    return dict(
        installed=tests["successful"] and tests["tests"] == 1112 and not tests["skipped"],
        regressions=previous["passed"] and previous["tests"] == 230 and not previous["changed"],
        road_tests=roads["passed"] and roads["tests"] == 12,
        histories=history["passed"] and history["streams"] == 41 and history["matching_actions"] == 6109
                  and not history["over_200ms"],
        puzzles=puzzles["passed"] and puzzles["matching_actions"] == 447,
        starters=stock["passed"] and len(stock["comparison"]) == 4 and all(
            g["matching_controls"] == g["matching_pictures"] == 149 for g in stock["comparison"].values()),
    )


def repeat(root, pin, first):
    folder = root / "followup"
    build = read(folder / "build.json")
    assert build["route_patch"] == digest(root / "route.patch")
    assert build["patch"] == first["patch"] and build["parent"] == first["parent"]
    assert {k for k, v in first["files"].items() if build["files"][k] != v} == {"moving_lanes.py"}
    before = read(root / "transfer/registration.json")
    after = read(folder / "registration.json")
    assert before["cases"] == after["cases"] and before["controls"] == after["controls"]
    scored = comparison(root, "followup", pin, build)
    earlier = read(root / "transfer/results.json")
    repeated = read(folder / "results.json")
    for game in scored:
        assert earlier["games"][game]["players"]["parent"] == repeated["games"][game]["players"]["parent"]
    checks = retention(folder, build)
    routes = read(folder / "routes-tests.json")
    assert routes["modules"] == read(folder / "traffic-tests.json")["modules"]
    checks["routes"] = routes["passed"] and routes["tests"] == 10
    return dict(games=scored, checks=checks, retained=all(checks.values()))


def check(root, rematch, transfer, followup):
    build = read(root / "build.json")
    assert build["parent"] == setup["PARENT"] and digest(root / "traffic.patch") == build["patch"]
    known = comparison(root, "rematch", rematch, build)
    new = comparison(root, "transfer", transfer, build)
    for name, pin in (("parent", setup["RANKED"]), ("previous", build["parent"])):
        baseline = read(root / (name + "-baseline.json"))
        assert baseline["notebook"] == pin and baseline["lights"] == 0
        assert baseline["matched"] == baseline["skips"] == 149
    wins = sum(p["trial"]["score"] > p["parent"]["score"] for p in new.values())
    losses = sum(p["trial"]["score"] < p["parent"]["score"] for p in (known | new).values())
    gates = dict(
        known=known["cross"]["trial"]["score"] >= 6,
        transfer=wins >= 2, retained=losses == 0,
        **retention(root, build),
    )
    return dict(known=known, fresh=new, fresh_wins=wins, losses=losses, gates=gates,
                passed=all(gates.values()), familiar_rematch=repeat(root, followup, build))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("rematch")
    cli.add_argument("transfer")
    cli.add_argument("followup")
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    print(json.dumps(check(**vars(args)), indent=2, allow_nan=False))
