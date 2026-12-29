"""Apply the local practice rule after independently regrading all three sets."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
from runpy import run_path


RESULTS = run_path(str(Path(__file__).with_name('prepare.py')))["RESULTS"]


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
            assert pair["matched_pictures"] == (pair["first_difference"] or 596)
    delta = {key: g["players"]["trial"]["score"] - g["players"]["parent"]["score"]
             for key, g in games.items()}
    wins = [game for game, value in delta.items() if value > 0]
    losses = [game for game, value in delta.items() if value < 0]
    assert len(wins) == report["outcomes"]["trial"] and len(losses) == report["outcomes"]["parent"]
    minimum = {"known": 0, "fresh": 3, "unseen": 2}[name]
    prior_losses = []
    if name != "unseen":
        prior = previous / name / "results.json"
        assert digest(prior) == RESULTS[name]
        baseline = read(prior)["games"]
        for key, game in games.items():
            prior_players = baseline[key]["players"]
            now = game["players"]
            assert now["parent"] == prior_players["parent"]
            if now["trial"]["score"] < prior_players["trial"]["score"]:
                prior_losses.append(key)
    return dict(registration=registration, results=digest(folder / "results.json"), delta=delta,
                improved=wins, regressed=losses, minimum=minimum,
                below_previous_experiment=prior_losses,
                passed=len(wins) >= minimum and not losses and not prior_losses)


def select(root, previous, pins):
    build = read(root / "build.json")
    assert digest(root / "controls.patch") == build["patch"]
    tests = read(root / "regressions.json")
    assert all(tests["sha256"]["modules/" + file] == value for file, value in build["files"].items())
    archived = read(root / "retention.json")
    assert archived["notebook"] == build["notebook"] and archived["reference"] == build["parent"]
    stable = (archived["passed"] and archived["matching_actions"] == 447 and
              tests["passed"] and all(case["passed"] for case in tests["suites"].values()))
    suite = read(root / "tests.json")
    assert suite["notebook"] == suite["normal_rebuild"] == build["notebook"]
    stock = read(root / "stock-comparison.json")
    assert stock["runs"]["challenger"]["notebook"] == build["notebook"]
    for field in ("matching_controls", "matching_pictures"):
        assert sum(row[field] for row in stock["comparison"].values()) == 596
    stable = stable and suite["successful"] and stock["passed"]
    results = {name: assess(root, name, build, pin, previous) for name, pin in pins.items()}
    advance = stable and all(group["passed"] for group in results.values())
    return dict(parent=build["parent"], challenger=build["notebook"], tests=tests["tests"], retention=stable,
                installed_tests=suite["tests"], starters=stock["passed"], comparisons=results,
                advance=advance, local_player=build["notebook"] if advance else build["parent"])


if __name__ == "__main__":
    args = ArgumentParser(description=__doc__)
    args.add_argument("root", type=Path)
    args.add_argument("previous", type=Path)
    args.add_argument("known")
    args.add_argument("fresh")
    args.add_argument("unseen")
    if not __debug__ or not sys.flags.isolated:
        args.error("Use python -I -B with assertions enabled")
    values = args.parse_args()
    pins = {name: getattr(values, name) for name in ("known", "fresh", "unseen")}
    print(json.dumps(select(values.root, values.previous, pins), indent=2))
