"""Apply the local practice rule to the registered pairs and winning trajectories."""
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
    assert len(games) == 4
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
    minimum = {"rematch": 3, "transfer": 2}[name]
    return dict(registration=registration, results=digest(folder / "results.json"), delta=delta,
                improved=wins, regressed=losses, minimum=minimum, invalid=invalid,
                passed=not invalid and len(wins) >= minimum and not losses)


def retained(previous, build, history):
    """Check each successful trajectory against its own registered camera inputs."""
    assert digest(previous / "selection.json") == PRIOR
    selection = read(previous / "selection.json")
    assert selection["local_player"] == build["parent"]
    assert history["notebook"] == build["notebook"]
    expected = set()
    for role, study in (("parent", "first-moves"), ("trial", "motion-controls")):
        base = previous.parent / study
        for group in ("known", "fresh", "unseen"):
            source = base / group / "results.json"
            reference = history["references"][study][group]
            assert digest(source) == reference["results"]
            assert digest(source.with_name("registration.json")) == reference["registration"]
            result = read(source)
            current = previous / group / "results.json"
            assert digest(current) == selection["comparisons"][group]["results"]
            baseline = read(current)["games"]
            for key, pair in result["games"].items():
                card = pair["players"]["trial"]
                assert baseline[key]["players"][role] == card
                if card["score"] != 8:
                    continue
                name = f"{group}/{key}-{role}"
                expected.add(name)
                replay = history["games"][name]
                assert replay["original_score"] == 8 and replay["seed"] == card["seed"]
                assert replay["recorded_notebook"] == card["notebook"]
                assert replay["ordered_requests"] == card["ordered_requests"]
                assert replay["original_relay_ms"] == card["relay_ms"]
                assert card["relay_ms"]["maximum"] < 200
    assert len(expected) == history["streams"] == 22 and expected == set(history["games"])
    return (history["passed"] and history["matching_actions"] == 3278
            and history["camera_samples"] == 13112 and history["verified_receipts"] == 3256
            and history["over_200ms"] == history["mismatches"] == 0
            and all(game["passed"] and game["matching_actions"] == 149
                    and not game["replay_and_validation_ms"]["over_200ms"]
                    for game in history["games"].values()))


def select(root, previous, pins):
    assert set(pins) == {"rematch", "transfer"}
    build = read(root / "build.json")
    history = read(root / "history.json")
    preserved = retained(previous, build, history)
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
    assert tests["tests"] == 164 and len(tests["suites"]) == 30
    assert suite["tests"] == 1112 and suite["skipped"] == 0
    stable = stable and suite["successful"] and stock["passed"]
    timely = (aim["shots"]["trial"]["hits"] == 168 and aim["targets"]["trial"]["hits"] >= 1002
              and aim["targets"]["trial"]["latency_ms"]["50"] < 22.5
              and all(aim[name]["checks"][role] for name in ("shots", "targets") for role in ("parent", "trial")))
    results = {name: assess(root, name, build, pin) for name, pin in pins.items()}
    advance = preserved and stable and timely and all(group["passed"] for group in results.values())
    return dict(parent=build["parent"], challenger=build["notebook"], tests=tests["tests"], retention=stable,
                history=preserved, history_sha256=digest(root / "history.json"),
                installed_tests=suite["tests"], starters=stock["passed"], aiming=timely, comparisons=results,
                advance=advance, local_player=build["notebook"] if advance else build["parent"])


if __name__ == "__main__":
    args = ArgumentParser(description=__doc__)
    args.add_argument("root", type=Path)
    args.add_argument("previous", type=Path)
    args.add_argument("rematch")
    args.add_argument("transfer")
    if not __debug__ or not sys.flags.isolated:
        args.error("Use python -I -B with assertions enabled")
    values = args.parse_args()
    pins = {name: getattr(values, name) for name in ("rematch", "transfer")}
    print(json.dumps(select(values.root, values.previous, pins), indent=2))
