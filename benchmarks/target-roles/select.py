"""Apply the offline practice rule to the registered pairs and 41 winning runs."""
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path
import json
import sys


runner = run_path(str(Path(__file__).with_name("prepare.py")))
GROUPS, PRIOR = runner["GROUPS"], runner["PRIOR"]
digest, read = runner["digest"], runner["read"]


def retained(previous, build, history):
    """Bind every replay to its own grade, including the two distinct cargo streams."""
    assert digest(previous / "selection.json") == PRIOR
    selection = read(previous / "selection.json")
    assert selection["local_player"] == build["parent"] == runner["PARENT"]
    assert history["notebook"] == build["notebook"]
    assert {"agent.py", "paddle.py", "targeting.py"} <= history["loaded"].keys()
    assert all(build["files"][name] == pin for name, pin in history["loaded"].items())
    assert digest(previous / "history.json") == selection["history_sha256"]
    references = read(previous / "history.json")["references"]
    references["motion-tracks"] = {
        group: dict(registration=pins["registration"], results=pins["results"])
        for group, pins in selection["comparisons"].items()
    }
    assert history["references"] == references
    expected = set()
    for study, groups in references.items():
        role = "parent" if study == "first-moves" else "trial"
        for group, reference in groups.items():
            source = previous.parent / study / group
            assert digest(source / "registration.json") == reference["registration"]
            assert digest(source / "results.json") == reference["results"]
            plan = read(source / "registration.json")
            result = read(source / "results.json")
            assert result["registration"] == reference["registration"]
            for key, pair in result["games"].items():
                card = pair["players"]["trial"]
                if card["score"] != 8:
                    continue
                assert card["notebook"] == plan["books"]["trial"]
                assert card["agent"] == plan["agents"]["trial"]["agent.py"]
                assert card["seed"] == plan["cases"][key]["seed"]
                name = f"{group}/{key}-{role}"
                assert name not in expected, name
                expected.add(name)
                replay = history["games"][name]
                assert replay["original_score"] == 8 and replay["seed"] == card["seed"]
                assert replay["recorded_notebook"] == card["notebook"]
                assert replay["ordered_requests"] == card["ordered_requests"]
                assert replay["original_relay_ms"] == card["relay_ms"]
                assert card["relay_ms"]["maximum"] < 200
                assert replay["evidence"] == {k: v for k, v in card["evidence"].items() if k != "submission.parquet"}
    assert len(expected) == history["streams"] == 41 and expected == set(history["games"])
    return (history["passed"]
            and history["verified_requests"] == history["callbacks"] == history["matching_actions"] == 6109
            and history["camera_samples"] == 24436 and history["verified_receipts"] == 6068
            and history["over_200ms"] == history["mismatches"] == 0
            and all(game["passed"] and game["completed"] and game["failure"] is None
                    and game["matching_actions"] == game["callbacks"] == game["verified_requests"] == 149
                    and game["camera_samples"] == 596 and game["verified_receipts"] == 148
                    and not game["differences"] and not game["replay_and_validation_ms"]["over_200ms"]
                    and game["replay_and_validation_ms"]["maximum"] < 200
                    for game in history["games"].values()))


def regressions(root, previous, build, tests):
    assert digest(previous / "regressions.json") == "3b0460b47000f73303030d591a3544f6c7b3ad0c2c570bb5992bb90195fdc2db"
    prior = read(previous / "regressions.json")
    suites = tests["suites"]
    added = {"test_roles_click.py"}
    assert len(suites) == 37 and set(suites) == set(prior["suites"]) | added
    assert all(suites[name]["tests"] == case["tests"] for name, case in prior["suites"].items())
    assert sum(suites[name]["tests"] for name in prior["suites"]) == 222
    assert tests["tests"] == sum(case["tests"] for case in suites.values())
    expected = dict(prior["sha256"])
    expected.update({"modules/" + name: pin for name, pin in build["files"].items()})
    expected.update({name: digest(root / name) for name in added})
    assert tests["sha256"] == expected
    return (tests["passed"] and not tests["changed"]
            and all(case["passed"] and case["exit"] == 0 and case["tests"] > 0 for case in suites.values()))


def openings(root, previous, build):
    """Recount the replies and check the input hashes against the prior player's requests."""
    reader = run_path(str(root / "phrases.py"))
    report = read(root / "trial-phrases.json")
    baseline = read(root / "prior-phrases.json")
    registration = read(previous / "selection.json")["comparisons"]["transfer"]["registration"]
    assert report["registration"] == baseline["registration"] == registration == reader["REGISTRATION"]
    assert report["prompts"] == baseline["prompts"] == digest(root / "author-phrases.json") == reader["PHRASES"]
    assert report["delay"] == baseline["delay"] == reader["DELAY"]
    assert report["conflict"] == baseline["conflict"] == reader["CONFLICT"]
    assert report["notebook"] == build["notebook"]
    assert baseline["notebook"] == read(previous / "build.json")["notebook"]
    assert all(build["files"][key] == value for key, value in report["loaded"].items())
    plan = read(previous / "transfer/registration.json")
    prompts = read(root / "author-phrases.json")
    assert report["games"].keys() == baseline["games"].keys() == prompts.keys()
    correct = originals = withheld = 0
    requests = set()
    for name, variants in prompts.items():
        game = report["games"][name]
        prior = baseline["games"][name]
        case = plan["cases"][name]
        assert case["proof"] == [[4, "click", game["proof"]]]
        original = [case["registry"]["controls"], case["registry"]["description"]]
        assert len(game["trials"]) == 6
        for index, (words, before, now) in enumerate(zip([original, *variants], prior["trials"], game["trials"], strict=True)):
            assert [now["controls"], now["goal"]] == [before["controls"], before["goal"]] == words
            for key in ("normal", "delayed", "conflict"):
                assert now[key]["request"] == before[key]["request"]
                requests.add(now[key]["request"])
            hit = reader["opening_click"](now["normal"], game["proof"])
            correct += hit
            originals += index == 0 and hit
            withheld += sum(now[key]["tool"] == "skip" for key in ("delayed", "conflict"))
    assert len(requests) == 3 * report["total"] == 36
    assert (originals, correct, withheld) == (report["original"], report["compatible"], report["withheld"])
    return report["passed"] and originals == 2 and correct >= 10 and withheld == 24


def comparisons(root, previous, build, pins):
    assert pins.keys() == GROUPS.keys()
    # The #391 assessor checks pair clocks, replays, picture prefixes and win
    # thresholds. It loads its own prepare.py at import time.
    binding = previous.parent / "motion-binding"
    assert digest(binding / "select.py") == "8328854c49d60b383cf46d712ecccc70c6d34758826f651202378dce45a8ce27"
    assert digest(binding / "prepare.py") == "590f97236422cf66efc9ec5da2119529908c6b7c90d8e6c96d6f06099c87e1b4"
    assess = run_path(str(binding / "select.py"))["assess"]
    results = {}
    for group, names in GROUPS.items():
        results[group] = assess(root, group, build, pins[group])
        controls = read(root / group / "controls.json")
        assert tuple(controls["verified"]) == names
        assert all(controls["observations"][name]["score"] == 1 for name in names)
    return results


def select(root, previous, pins):
    build = read(root / "build.json")
    history = read(root / "history.json")
    preserved = retained(previous, build, history)
    assert build["changed"] == ["paddle.py", "targeting.py"]
    assert digest(root / "controls.patch") == build["patch"]
    tests = read(root / "regressions.json")
    stable = regressions(root, previous, build, tests)
    archived = read(root / "retention.json")
    assert archived["notebook"] == build["notebook"]
    assert archived["reference"] == "20ad02903e449c418e57c02b1fb8cd13f876a3cfe1499a44bbcd66a4f07d4f72"
    assert all(build["files"][name] == pin for name, pin in archived["loaded"].items())
    stable = (stable and archived["passed"] and archived["mismatches"] == 0
              and archived["matching_actions"] == archived["callbacks"] == archived["verified_requests"] == 447
              and archived["camera_samples"] == 1788 and archived["verified_receipts"] == 444)
    suite = read(root / "tests.json")
    assert suite["notebook"] == suite["normal_rebuild"] == build["notebook"]
    assert suite["agent"] == build["files"]["agent.py"]
    assert suite["tests"] == suite["discovered"] == 1112 and suite["skipped"] == 0
    assert suite["errors"] == suite["failures"] == suite["expected_failures"] == suite["unexpected_successes"] == 0
    stock = read(root / "stock-comparison.json")
    assert stock["runs"]["challenger"]["notebook"] == build["notebook"]
    assert len(stock["comparison"]) == 4
    assert all(row["matching_controls"] == row["matching_pictures"] == 149 and row["qualifies"]
               for row in stock["comparison"].values())
    for run in stock["runs"].values():
        assert run["input_timeouts"] == 0 and run["relay_ms"].keys() == stock["comparison"].keys()
        assert all(row["count"] == 149 and row["receipts"] == 148 and row["maximum"] < 200
                   for row in run["relay_ms"].values())
    stable = stable and suite["successful"] and stock["passed"]
    aim = read(root / "aim.json")
    assert (aim["parent"], aim["trial"]) == (build["parent"], build["notebook"])
    timely = (aim["shots"]["trial"]["hits"] == 168 and aim["targets"]["trial"]["hits"] >= 1002
              and aim["targets"]["trial"]["latency_ms"]["50"] < 22.5)
    for name, windows in (("shots", 168), ("targets", 1008)):
        for role in ("parent", "trial"):
            row = aim[name][role]
            assert row["windows"] == windows and row["controls"] == 2 * windows
            clean = row["late"] == row["failed_controls"] == row["forbidden_hits"] == 0
            timely = timely and aim[name]["checks"][role] and clean
    interpreted = openings(root, previous, build)
    results = comparisons(root, previous, build, pins)
    advance = preserved and stable and timely and interpreted and all(group["passed"] for group in results.values())
    return dict(parent=build["parent"], challenger=build["notebook"], tests=tests["tests"], retention=stable,
                history=preserved, history_sha256=digest(root / "history.json"),
                openings=interpreted, openings_sha256=digest(root / "trial-phrases.json"),
                installed_tests=suite["tests"], starters=stock["passed"], aiming=timely, comparisons=results,
                advance=advance, local_player=build["notebook"] if advance else build["parent"])


if __name__ == "__main__":
    args = ArgumentParser(description=__doc__)
    args.add_argument("root", type=Path)
    args.add_argument("previous", type=Path)
    for group in GROUPS:
        args.add_argument(group)
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        args.error("Use python -I -B with assertions enabled")
    values = args.parse_args()
    pins = {name: getattr(values, name) for name in GROUPS}
    print(json.dumps(select(values.root, values.previous, pins), indent=2, allow_nan=False))
