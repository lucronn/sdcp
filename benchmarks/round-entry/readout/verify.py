"""Evaluate the eighth revision separately, using the original qualification checks."""
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
EARLIER = HERE.parent
REMATCH = "9348b5b50ef7404c4915c15a638d760386421f5823b18cf44e4cdb19d95d6558"
NEW = "ce889e8bde0ea7bf45e14fddc2880da9dcd34f975836a39eb489aae92a118f5a"


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def qualify(build):
    tests = run_path(str(EARLIER / "qualification.py"))
    checks = tests["checks"](HERE, build)
    extra = {"handoff": 8, "prompt": 7, "grid": 8, "language": 10,
             "conditions": 10, "sign": 8, "lanes": 4, "play": 8,
             "gestures": 5, "letters": 5, "intent": 10, "preview": 8, "first_play": 3,
             "confidence": 5, "launch": 8, "drop": 4, "shot": 4,
             "board_scope": 6, "mouse": 5, "runner": 5, "poststart": 9,
             "caption": 5, "penalty": 4, "legend": 4, "hints": 7}
    for key, number in extra.items():
        case = read(HERE / (key + "-tests.json"))
        assert case["passed"] and case["tests"] == number
        assert case["modules"] and all(build["files"][k] == pin for k, pin in case["modules"].items())
    before = read(EARLIER / "roles/trial-audit.json")
    after = read(HERE / "trial-audit.json")
    for name, case in before["cases"].items():
        newer = after["cases"][name]
        for key, result in case["results"].items():
            if result["matched"]:
                assert newer["results"][key]["matched"]
    with TemporaryDirectory() as temp:
        root = Path(temp)
        (root / "reference-audit.json").symlink_to(EARLIER / "reference-audit.json")
        (root / "trial-audit.json").symlink_to(HERE / "trial-audit.json")
        comparison = tests["replays"](root, build)
    assert comparison["passed"] and comparison["current"] >= 78
    concurrent = read(HERE / "concurrent-audit.json")
    assert digest(HERE / "concurrent-audit.json") == "6080e02a6199da1eeb04e95490b21b4fb3ee5587792865cf0225cd6926eafd61"
    assert digest(HERE / "trial-audit.json") == "9d65fd9ac75be58a0633fcb6c4dab4ac568959a377517dd7b1d86c839ae385fb"
    peaks = dict(concurrent_ms=concurrent["max_ms"], isolated_ms=after["max_ms"])
    # Each audit compiles the notebook's native helpers in a new temporary directory.
    # Pin both sets of binary hashes above and compare the helper names and all source hashes.
    assert len(after["helpers"]) == 8
    assert concurrent.pop("helpers").keys() == after.pop("helpers").keys()
    # Keep the slow pass and require identical inputs and outcomes on the full rerun.
    for report in (concurrent, after):
        rows = [r for case in report["cases"].values() for r in case["results"].values()]
        assert len(rows) == 96 and max(row["max_ms"] for row in rows) == report["max_ms"]
        for row in [report, *rows]:
            for metric in ("max_ms", "p95_ms", "median_ms"):
                row.pop(metric)
    assert concurrent == after
    return dict(checks, additional=sum(extra.values()), matches=comparison["current"], **peaks)


def rematch(build):
    folder = HERE / "rematch"
    assert digest(folder / "registration.json") == REMATCH
    plan = read(folder / "registration.json")
    previous = read(EARLIER / "roles/fresh/registration.json")
    for key in ("cases", "controls", "readers", "sdk", "fps", "grid"):
        assert plan[key] == previous[key]
    report = read(folder / "results.json")
    assert report["registration"] == REMATCH
    original = read(EARLIER / "roles/fresh/results.json")
    replay = read(folder / "trial-replay.json")
    assert replay["registration"] == REMATCH and replay["notebook"] == build["notebook"]
    assert replay["matching_actions"] == replay["calls"] == 894
    outcomes = {}
    for name, game in report["games"].items():
        players = game["players"]
        for key in ("ranked", "reference"):
            assert players[key] == original["games"][name]["players"][key]
        card = players["trial"]
        assert card["notebook"] == build["notebook"] and card["relay_ms"]["maximum"] < 200
        assert card["ordered_requests"] == replay["games"][name]["ordered_requests"]
        assert (card["steps"], card["receipts"], card["pictures"]) == (149, 148, 596)
        outcomes[name] = {k: card[k] for k in ("entry_s", "first_point_s", "score")}
    assert len(outcomes) == 6
    return outcomes


def evaluate():
    build = read(HERE / "build.json")
    assert build["previous"] == read(EARLIER / "roles/build.json")["notebook"]
    assert build["patches"]["readout.patch"] == digest(HERE / "readout.patch")
    summary = run_path(str(EARLIER / "summary.py"))
    plan = read(HERE / "fresh/registration.json")
    assert plan["books"]["trial"] == build["notebook"]
    assert plan["series"]["build"] == digest(HERE / "build.json")
    # Supply the same files under the names the first, frozen judge expects.
    with TemporaryDirectory() as temp:
        root = Path(temp)
        (root / "openings.py").symlink_to(EARLIER / "openings.py")
        for name in ("prompts", "fresh", "ranked-openings.json", "reference-openings.json", "trial-openings.json"):
            (root / name).symlink_to(HERE / name)
        independent = summary["compare"](root, NEW)
    repeated = {}
    for label, folder in (("first", EARLIER), ("second", EARLIER / "followup"),
                          ("third", EARLIER / "transfer"), ("fourth", EARLIER / "meaning"),
                          ("fifth", EARLIER / "confidence"), ("sixth", EARLIER / "scope"),
                          ("seventh", EARLIER / "roles")):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "openings.py").symlink_to(EARLIER / "openings.py")
            (root / "prompts").symlink_to(folder / "prompts")
            (root / "trial-openings.json").symlink_to(HERE / f"{label}.json")
            repeated[label] = summary["first_turns"](root, plan, "trial")
            assert repeated[label]["passed"] and repeated[label]["correct"] == (18 if label == "seventh" else 24)
    return dict(notebook=build["notebook"], qualification=qualify(build), repeated_prompts=repeated,
                rematch=rematch(build), independent=independent, passed=independent["passed"])


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    print(json.dumps(evaluate(), indent=2))
