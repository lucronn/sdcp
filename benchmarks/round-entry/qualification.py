"""Summarize development evidence without folding familiar games into the new set."""
import json
from pathlib import Path
import sys


REFERENCE = "d8a79e7a25745a919d74ac05962f235624fe8a9e3909efd2b226713c3fbc1649"
FAMILIES = ("runner", "drag", "aim", "columns", "discs", "field")
ROAD = ("traffic", "routes", "roles", "strips", "directions", "marker", "grammar", "edge", "route")
FOCUSED = {"entry": 16, "pointer_rules": 8, "board_rules": 9}


def read(path):
    return json.loads(path.read_bytes())


def replays(root, build):
    old = read(root / "reference-audit.json")
    new = read(root / "trial-audit.json")
    assert old["notebook"] == REFERENCE
    assert new["notebook"] == build["notebook"] and new["modules"] == build["files"]
    for field in ("judge", "fresh", "inputs", "sdk"):
        assert new[field] == old[field]
    first = {}
    stalls = {}
    lost = []
    prior = current = 0
    assert old["cases"].keys() == new["cases"].keys()
    assert len(old["cases"]) == 16
    for family, case in old["cases"].items():
        pair = new["cases"][family]
        assert case["requests"] == pair["requests"] and case["moves"] == pair["moves"]
        assert len(case["results"]) == 6 and case["results"].keys() == pair["results"].keys()
        for variant, source in case["results"].items():
            trial = pair["results"][variant]
            assert source["brief"] == trial["brief"]
            for row in (source, trial):
                assert row["max_ms"] < 200
                if row["matched"]:
                    assert row["calls"] == row["decisions"] == 40
                else:
                    assert row["frame"] == 4 * row["calls"] and row["actual"] != row["expected"]
            prior += source["matched"]
            current += trial["matched"]
            label = f"{family}-{variant}"
            if source["matched"] and not trial["matched"]:
                lost.append(label)
            if family not in FAMILIES or not variant.startswith("fresh_"):
                continue
            if source.get("actual") != ["skip", {}]:
                continue
            if source["frame"] == 4:
                assert source["expected"][0] in ("press_key", "click")
                first[label] = trial.get("frame") != 4
            elif source["frame"] == 12:
                stalls[label] = trial.get("frame", 164) > 12
    assert prior == 69 and len(first) == 9 and len(stalls) == 2
    return dict(prior=prior, current=current, lost=lost, first=first, stalls=stalls,
                passed=sum(first.values()) >= 7 and not lost)


def checks(root, build):
    book = build["notebook"]
    files = build["files"]
    assert build["parent"] == REFERENCE
    for name, expected in [(s + "-tests", None) for s in ROAD] + [
            ("qualified-" + k, n) for k, n in FOCUSED.items()]:
        test = read(root / (name + ".json"))
        assert test["passed"] and test["modules"]
        assert all(files[k] == pin for k, pin in test["modules"].items())
        if expected is not None:
            assert test["tests"] == expected
    crossing = sum(read(root / (key + "-tests.json"))["tests"] for key in ROAD)
    assert crossing == 77
    suite = read(root / "tests.json")
    assert suite["notebook"] == suite["normal_rebuild"] == book and suite["agent"] == files["agent.py"]
    assert suite["tests"] == suite["discovered"] == 1112 and suite["successful"]
    assert not any(suite[k] for k in ("errors", "failures", "skipped", "expected_failures", "unexpected_successes"))
    earlier = read(root / "regressions.json")
    assert earlier["tests"] == 230 and earlier["passed"]
    assert all(earlier["sha256"]["modules/" + k] == pin for k, pin in files.items())
    wire = read(root / "serialization.json")
    assert wire["released_sha256"] == book and wire["upload_bytes"] <= 1048576
    history, puzzles = read(root / "history.json"), read(root / "retention.json")
    for games, count in ((history, 6109), (puzzles, 447)):
        assert games["notebook"] == book and games["passed"]
        assert games["matching_actions"] == games["verified_requests"] == count
        assert not games["mismatches"]
    assert len(history["games"]) == history["streams"] == 41 and not history["over_200ms"]
    starters = read(root / "stock-comparison.json")
    assert starters["passed"] and starters["runs"]["challenger"]["notebook"] == book
    assert len(starters["comparison"]) == 4
    for pair in starters["comparison"].values():
        assert pair["qualifies"] and pair["matching_pictures"] == pair["matching_controls"] == 149
    return dict(installed=1112, regressions=230, road=crossing, new=sum(FOCUSED.values()),
                earlier_decisions=6109, puzzle_moves=447, starter_turns=596,
                upload_bytes=wire["upload_bytes"])


def familiar(root, build):
    lab = root / "live"
    data = read(lab / "comparison.json")
    assert data["steps"] == 3576 and data["pictures"] == 14304 and data["receipts"] == 3552
    assert data["longest_ms"] < 200
    names = {f"{game}-{n}" for game in FAMILIES for n in (1, 2)}
    assert data["results"].keys() == names
    for side, book in (("reference", REFERENCE), ("trial", build["notebook"])):
        scores = read(lab / side / "scores.json")
        replay = read(lab / side / "replay.json")
        assert scores.keys() == replay["games"].keys() == names
        assert replay["notebook"] == book and replay["matches"] == 1788
        for key in names:
            game, event = scores[key], data["results"][key]
            assert game["notebook"] == book and game["progress"] == event[side]
            assert event["matching_prefix"] >= (event["first_different_reply"] or 596)
            assert game["ordered_requests"] == replay["games"][key]["ordered_requests"]
            assert game["steps"] == replay["games"][key]["matching_actions"] == 149
        rows = [event[side] for event in data["results"].values()]
        assert data["totals"][side] == dict(entries=sum(p["entry_frame"] is not None for p in rows),
                                           scored=sum(p["count"] > 0 for p in rows))
    return data["totals"]


if __name__ == "__main__":
    assert __debug__
    root = Path(sys.argv[1])
    build = read(root / "build.json")
    report = dict(notebook=build["notebook"], replays=replays(root, build),
                  checks=checks(root, build), familiar=familiar(root, build))
    print(json.dumps(report, indent=2, allow_nan=False))
