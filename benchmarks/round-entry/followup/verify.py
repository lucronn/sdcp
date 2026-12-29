"""Evaluate the two frozen trials separately, using the original qualification checks."""
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
EARLIER = HERE.parent
REMATCH = "00b4410af3382b6c551c74d53e73715b860166cd48ea61bb9c032d2f9ff6ded8"
NEW = "e9bdddb0fe939a13d88c3ff4a252eb676285bb17f533077b2241e7d8d0c20229"


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def qualify(build):
    tests = run_path(str(EARLIER / "qualification.py"))
    checks = tests["checks"](HERE, build)
    extra = {"handoff": 8, "prompt": 7, "grid": 8, "language": 10}
    for key, number in extra.items():
        case = read(HERE / (key + "-tests.json"))
        assert case["passed"] and case["tests"] == number
        assert case["modules"] and all(build["files"][k] == pin for k, pin in case["modules"].items())
    before = read(EARLIER / "trial-audit.json")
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
    return dict(checks, additional=sum(extra.values()), matches=comparison["current"])


def rematch(build):
    folder = HERE / "rematch"
    assert digest(folder / "registration.json") == REMATCH
    plan = read(folder / "registration.json")
    previous = read(EARLIER / "fresh/registration.json")
    for key in ("cases", "controls", "readers", "sdk", "fps", "grid"):
        assert plan[key] == previous[key]
    report = read(folder / "results.json")
    assert report["registration"] == REMATCH
    original = read(EARLIER / "fresh/results.json")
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
    assert build["previous"] == read(EARLIER / "build.json")["notebook"]
    assert build["patches"]["recovery.patch"] == digest(HERE / "recovery.patch")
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
    with TemporaryDirectory() as temp:
        root = Path(temp)
        (root / "openings.py").symlink_to(EARLIER / "openings.py")
        (root / "prompts").symlink_to(EARLIER / "prompts")
        (root / "trial-openings.json").symlink_to(HERE / "previous-openings.json")
        repeated = summary["first_turns"](root, plan, "trial")
    return dict(notebook=build["notebook"], qualification=qualify(build), repeated_prompts=repeated,
                rematch=rematch(build), independent=independent, passed=independent["passed"])


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    print(json.dumps(evaluate(), indent=2))
