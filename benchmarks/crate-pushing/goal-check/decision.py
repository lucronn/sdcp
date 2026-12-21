"""Reconcile the selection record with the puzzle, public circuit and installed run."""

import argparse
from hashlib import sha256
import json
from pathlib import Path

from results import HERE, count_matches, read, streams
from verify import validate


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def decision():
    identities = read(HERE.parent / "identity.json")
    puzzles = read(HERE / "results.json")
    selected = read(HERE / "selection.json")
    assert (
        selected["machine"] == "Mac" and selected["previous"] == identities["installed"]
    )
    assert selected["puzzles_sha256"] == digest(HERE / "results.json")
    qualifies = puzzles["qualifies_for_public_roster"]
    roster_run = (HERE / "public-games.json").is_file()
    assert qualifies == roster_run
    compatible = False
    if roster_run:
        from roster import report

        games = report()
        assert games == read(HERE / "public-games.json")
        assert selected["public_games_sha256"] == digest(HERE / "public-games.json")
        compatible = all(game["qualifies"] for game in games.values())
    expected = identities["trial" if compatible else "installed"]
    assert selected["selected"] == expected
    out = dict(
        selected=expected,
        eligible_on_puzzles=qualifies,
        completed_public_circuit=roster_run,
        passed_public_circuit=compatible,
    )
    if compatible:
        assert selected["active_source_rebuild"] == expected
        assert digest(HERE / "active-tests.txt") == selected["active_tests_sha256"]
        result = validate(HERE / "selected-check", expected)
        assert (
            result["win"]
            and result["levels"][0]["first"]
            == puzzles["boards"][1]["trial"]["first_picture"]
        )
        a = streams(HERE / "board-1-trial")
        b = streams(HERE / "selected-check")
        out["selected_run"] = dict(
            replies=result["replies"],
            win_s=result["win"]["seconds"],
            matching_win_time=result["win"]["seconds"]
            == puzzles["boards"][1]["trial"]["win_s"],
            pictures=count_matches(a[0], b[0], max(a[0])),
            controls=count_matches(a[1], b[1], max(a[1])),
        )
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    outcome = decision()
    if args.check:
        assert outcome == read(HERE / "decision.json")
    print(json.dumps(outcome, indent=2))
