"""Score the four original runs, the font profiles and the full source suites."""
import json
import re
import tarfile
from hashlib import sha256
from pathlib import Path

from verify_live import check


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def verify_archive_positions(report, original):
    expected_names = {"parent-minimal", "candidate-minimal", "parent-ordinary", "candidate-ordinary"}
    assert set(report["profiles"]) == expected_names
    with tarfile.open(original) as bundle:
        assert digest(original) == "9488083532d004180e790e589b7760990f009f0133902555678ad1a574abd31a"
        labels = {r["jpeg"]: r for r in json.load(bundle.extractfile("boards.json"))}
        assert len(labels) == 32 and sum(row["reserved"] for row in labels.values()) == 8
        for key in labels:
            assert sha256(bundle.extractfile(key + ".jpg").read()).hexdigest() == key
    decisions = {}
    for name, profile in report["profiles"].items():
        rows = profile["rows"]
        assert len(rows) == len(labels) and {r["jpeg"] for r in rows} == set(labels)
        decisions[name] = {}
        for row in rows:
            expected = labels[row["jpeg"]]
            assert all(row[k] == expected[k] for k in ("host","seed","position","reserved"))
            observed = row["read"]
            state = "unread" if observed is None else "exact" if observed == expected["board"] else "incorrect"
            assert row["status"] == state, (name, row["jpeg"], state, row["status"])
            decisions[name][row["jpeg"]] = state
        assert all(profile[state] == list(decisions[name].values()).count(state)
                   for state in ("exact","unread","incorrect"))
    minimal = decisions["candidate-minimal"]
    ordinary = decisions["candidate-ordinary"]
    met = (all(s == "exact" for s in minimal.values()) and
           "unread" in decisions["parent-minimal"].values() and "incorrect" not in ordinary.values() and
           all(state != "exact" or ordinary[key] == "exact" for key, state in decisions["parent-ordinary"].items()))
    assert met == report["met_archive_criteria"]
    return met


def qualify(folder, identity, hosted):
    system = read(folder / "system.json")
    records = read(folder / "suites.json")
    suites = {}
    for profile, record in records.items():
        log = (folder / record["log"]).read_text()
        total = re.search(r"^Ran (\d+) tests? in ", log, re.MULTILINE)
        assert total is not None, profile
        suites[profile] = dict(tests=int(total[1]), ok=log.rstrip().endswith("OK") and record["exit_code"] == 0,
                               failures=re.findall(r"^(?:FAIL|ERROR): ([^\n]+)", log, re.MULTILINE))
    arm = read(folder / "arm-board-profile.json")
    fresh = check(folder / "live", identity)
    archives = {}
    archived_gates = []
    for host, report in [("hosted", hosted), ("arm", arm)]:
        archived_gates.append(verify_archive_positions(report, Path(__file__).with_name("original-boards.tar.gz")))
        scores = {}
        for name, profile in report["profiles"].items():
            rows = profile["rows"]
            assert len(rows) == len({r["jpeg"] for r in rows}) == 32
            expected = {k: sum(r["status"] == k for r in rows) for k in ("exact", "unread", "incorrect")}
            assert all(profile[k] == n for k,n in expected.items())
            assert sum(expected.values()) == 32
            assert sum(r["reserved"] for r in rows) == 8
            if name.endswith("minimal"):
                assert not any(profile["fonts"].values())
            scores[name] = dict(**expected, reserved_exact=sum(r["reserved"] and r["status"]=="exact" for r in rows))
        archives[host] = scores
    scope = read(folder / "scope.json")
    gates = {
        "fresh_linux": system["arch"]=="aarch64" and arm["os"]=="Linux" and hosted["os"]=="Linux",
        "minimal_font_problem_reproduced": not suites["parent-minimal"]["ok"] and bool(suites["parent-minimal"]["failures"]),
        "normal_parent_suite": suites["parent-ordinary"]["ok"] and suites["parent-ordinary"]["tests"]==491,
        "full_candidate_suites": all(suites["candidate-"+p]["ok"] and suites["candidate-"+p]["tests"]==identity["source_tests"]
                                     for p in ("minimal","ordinary")),
        "archived_boards": all(archived_gates),
        "two_live_boards": fresh["met_fresh_criteria"],
        "unchanged_planner_and_other_readers": scope.get("shared_code_change")=="number_models" and scope.get("digit_rasters_matched")==180,
        "notebook_size": identity["notebook_extra_bytes"] <= 32*1024,
    }
    return dict(system=system, suites=suites, archived_readings=archives, games=fresh["games"], scope=scope,
                registered_checks=gates, qualified=all(gates.values()))


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("originals", "identities", "hosted"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    print(json.dumps(qualify(args.originals,read(args.identities),read(args.hosted)),indent=2))
