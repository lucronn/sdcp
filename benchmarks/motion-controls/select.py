"""Apply the local practice rule after independently regrading all four sets."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
from runpy import run_path


PRIOR = run_path(str(Path(__file__).with_name("prepare.py")))["PRIOR"]


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def assess(root, name, build, registration, previous):
    folder = root / name
    assert digest(folder / "registration.json") == registration
    plan = read(folder / "registration.json")
    assert plan["books"] == {"parent": build["parent"], "trial": build["notebook"]}
    assert plan["series"] == dict(set=name, notebook=build["notebook"], build=digest(root / "build.json"))
    assert plan["agents"]["trial"] == build["files"]
    assert digest(folder / "controls.json") == plan["controls"]
    report = read(folder / "results.json")
    assert report["registration"] == registration
    games = report["games"]
    assert list(games) == list(plan["cases"]) == read(folder / "controls.json")["verified"]
    assert len(games) == (6 if name == "known" else 4)
    invalid = [key for key, game in games.items() if game["winner"] == "invalid"]
    assert len(invalid) == report["outcomes"].get("invalid", 0)
    assert bool(invalid) == bool(report.get("rejection"))
    for role, pin in plan["books"].items():
        replay = read(folder / f"{role}-replay.json")
        assert replay["registration"] == registration and replay["notebook"] == pin
        assert replay["matching_actions"] == replay["calls"] == 149 * len(games)
        assert replay["verified_pictures"] == 596 * len(games)
        assert replay["receipts"] == 148 * len(games)
        for key, pair in games.items():
            recorded = pair["players"][role]
            checked = replay["games"][key]
            assert recorded["notebook"] == pin and recorded["seed"] == plan["cases"][key]["seed"]
            assert recorded["ordered_requests"] == checked["ordered_requests"]
            assert recorded["calls"] == checked["controls"]
            assert recorded["relay_ms"]["maximum"] < 200
            if key in invalid:
                assert pair["first_difference"] is None
                assert pair["matched_pictures"] + 1 == pair["different_pictures"][0]["frame"] <= 596
                assert all(row["parent"] != row["trial"] for row in pair["different_pictures"])
            else:
                assert pair["matched_pictures"] == (pair["first_difference"] or 596)
    delta = {key: g["players"]["trial"]["score"] - g["players"]["parent"]["score"]
             for key, g in games.items() if key not in invalid}
    wins = [game for game, value in delta.items() if value > 0]
    losses = [game for game, value in delta.items() if value < 0]
    assert len(wins) == report["outcomes"]["trial"] and len(losses) == report["outcomes"]["parent"]
    minimum = {"known": 0, "fresh": 0, "unseen": 2, "motion": 2}[name]
    if name != "motion":
        assert digest(previous / "selection.json") == PRIOR
        prior = previous / name / "results.json"
        assert digest(prior) == read(previous / "selection.json")["comparisons"][name]["results"]
        baseline = read(prior)["games"]
        assert list(games) == list(baseline)
        for key, game in games.items():
            assert game["players"]["parent"] == baseline[key]["players"]["trial"]
    missed = [game for game in ("serve", "track") if name == "unseen" and game not in wins]
    return dict(registration=registration, results=digest(folder / "results.json"), delta=delta,
                improved=wins, regressed=losses, minimum=minimum,
                missed_rematches=missed, invalid=invalid,
                passed=not invalid and len(wins) >= minimum and not losses and not missed)


def select(root, previous, pins):
    build = read(root / "build.json")
    assert digest(root / "controls.patch") == build["patch"]
    tests = read(root / "regressions.json")
    assert all(tests["sha256"]["modules/" + file] == value for file, value in build["files"].items())
    archived = read(root / "retention.json")
    assert archived["notebook"] == build["notebook"] and archived["reference"] == "20ad02903e449c418e57c02b1fb8cd13f876a3cfe1499a44bbcd66a4f07d4f72"
    stable = (archived["passed"] and archived["matching_actions"] == 447 and
              tests["passed"] and all(case["passed"] for case in tests["suites"].values()))
    suite = read(root / "tests.json")
    assert suite["notebook"] == suite["normal_rebuild"] == build["notebook"]
    stock = read(root / "stock-comparison.json")
    assert stock["runs"]["challenger"]["notebook"] == build["notebook"]
    for field in ("matching_controls", "matching_pictures"):
        assert sum(row[field] for row in stock["comparison"].values()) == 596
    aim = read(root / "aim.json")
    assert (aim["parent"], aim["trial"]) == (build["parent"], build["notebook"])
    assert tests["tests"] == sum(s["tests"] for s in tests["suites"].values())
    assert tests["tests"] > 135 and len(tests["suites"]) == 28
    assert suite["tests"] == 1112 and suite["skipped"] == 0
    stable = stable and suite["successful"] and stock["passed"]
    timely = aim["passed"] and all(aim[name]["passed"] and all(aim[name]["checks"].values())
                                   for name in ("shots", "targets"))
    results = {name: assess(root, name, build, pin, previous) for name, pin in pins.items()}
    advance = stable and timely and all(group["passed"] for group in results.values())
    return dict(parent=build["parent"], challenger=build["notebook"], tests=tests["tests"], retention=stable,
                installed_tests=suite["tests"], starters=stock["passed"], aiming=timely, comparisons=results,
                advance=advance, local_player=build["notebook"] if advance else build["parent"])


if __name__ == "__main__":
    args = ArgumentParser(description=__doc__)
    args.add_argument("root", type=Path)
    args.add_argument("previous", type=Path)
    args.add_argument("known")
    args.add_argument("fresh")
    args.add_argument("unseen")
    args.add_argument("motion")
    if not __debug__ or not sys.flags.isolated:
        args.error("Use python -I -B with assertions enabled")
    values = args.parse_args()
    pins = {name: getattr(values, name) for name in ("known", "fresh", "unseen", "motion")}
    print(json.dumps(select(values.root, values.previous, pins), indent=2))
