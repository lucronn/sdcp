"""Recount the two wording tests and the full camera comparisons."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from sys import argv


def read(file):
    return json.loads(file.read_bytes())


def score(root):
    first, released = root / "first", root
    players = read(first / "freeze.json")["notebooks"], read(released / "freeze.json")["notebooks"]
    assert players[0]["parent"] == players[1]["parent"]
    reference = read(first / "parent.json")["evidence"]
    assert sum(row["verified_requests"] for row in reference.values()) == 794
    results = {}
    for title, folder, source, filename, identity in (
        ("earlier_first_set", first, first, "parent.json", players[0]["parent"]),
        ("first_attempt", first, first, "revised.json", players[0]["trial"]),
        ("revision_on_first_set", first, released, "initial-retest.json", players[1]["trial"]),
        ("earlier_second_set", released, released, "parent.json", players[1]["parent"]),
        ("revision_second_set", released, released, "revised.json", players[1]["trial"]),
    ):
        report = read(source / filename)
        assert report["notebook"] == identity and report["evidence"] == reference
        inputs = (folder / "prompts.json").read_bytes()
        study = report["blind"]
        assert study["sha256"] == sha256(inputs).hexdigest()
        answers = json.loads(inputs)
        assert [len(answers[k]) for k in ("positive", "negative")] == [24, 24]
        cases = study["cases"]
        assert len(cases) == len({c["clause"] for c in cases}) == 48
        assert study["source_request"] == reference["walk"]["first_request"]
        click = report["variants"]["original"]["games"]["walk"]["expected_first"]
        assert click["tool"] == "click"
        counts = Counter()
        misses = []
        for row in cases:
            kind = row["kind"]
            assert row["clause"] in answers[kind]
            expected = click if kind == "positive" else {"tool": "skip", "params": {}}
            assert row["expected"] == expected and row["correct"] == (row["actual"] == expected)
            if row["correct"]:
                counts[kind] += 1
            else:
                misses.append(row["clause"])
        assert all(study[k] == counts[k] for k in answers)
        passed = counts["positive"] >= 18 and counts["negative"] == 24
        assert study["passed"] == passed
        variants = {}
        for name, limit in (("original", 794), ("by", 645), ("purpose_first", 645)):
            variant = report["variants"][name]
            games = list(variant["games"].values())
            assert sum(g["calls"] for g in games) == limit
            starts = sum(g["first"] == g["expected_first"] for g in games)
            assert starts == variant["matching_launches"]
            total = sum(g["matching_actions"] for g in games)
            assert total == variant["matching_actions"]
            assert total == limit - sum(len(g["differences"]) for g in games)
            variants[name] = dict(matching_launches=starts, launches=len(games),
                                  actions_matched=total, actions=limit,
                                  conditioned_calls=variant["conditioned_calls"])
            passed = passed and total == limit
        assert variants["original"]["actions_matched"] == 794
        assert report["passed"] == passed
        results[title] = dict(notebook=identity, instructed_clicks=counts["positive"],
                              correct_waits=counts["negative"], missed=misses,
                              replays=variants, passed=passed)
    return results


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    print(json.dumps(score(Path(argv[1])), indent=2))
