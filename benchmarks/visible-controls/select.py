"""Apply the local practice rule after independently regrading both sets."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def assess(root, name, build, registration):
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
    minimum = 3 if name == "known" else 2
    return dict(registration=registration, results=digest(folder / "results.json"), delta=delta,
                improved=wins, regressed=losses, minimum=minimum,
                passed=len(wins) >= minimum and not losses)


def select(root, known, fresh):
    build = read(root / "build.json")
    assert digest(root / "controls.patch") == build["patch"]
    tests = read(root / "regressions.json")
    assert all(tests["sha256"]["modules/" + file] == value for file, value in build["files"].items())
    archived = read(root / "retention.json")
    assert archived["notebook"] == build["notebook"] and archived["reference"] == build["parent"]
    stable = (archived["passed"] and archived["matching_actions"] == 447 and
              tests["passed"] and all(case["passed"] for case in tests["suites"].values()))
    results = {name: assess(root, name, build, pin) for name, pin in (("known", known), ("fresh", fresh))}
    advance = stable and all(group["passed"] for group in results.values())
    return dict(parent=build["parent"], challenger=build["notebook"], tests=tests["tests"], retention=stable,
                comparisons=results, advance=advance, local_player=build["notebook"] if advance else build["parent"])


if __name__ == "__main__":
    args = ArgumentParser(description=__doc__)
    args.add_argument("root", type=Path)
    args.add_argument("known")
    args.add_argument("fresh")
    if not __debug__ or not sys.flags.isolated:
        args.error("Use python -I -B with assertions enabled")
    values = args.parse_args()
    print(json.dumps(select(values.root, values.known, values.fresh), indent=2))
