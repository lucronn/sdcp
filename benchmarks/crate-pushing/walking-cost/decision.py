"""Match the Mac selection to its puzzle results, public circuit and installed replay."""

import argparse
from hashlib import sha256
import json
import tarfile

from results import HERE, read, results, score


def trace(folder):
    with tarfile.open(folder / "game.tar.gz") as archive:
        pictures = json.load(archive.extractfile("pictures.json"))
        rows = list(map(json.loads, archive.extractfile("turns.jsonl")))
    return (
        [item for packet in pictures for item in packet["recent"]],
        [[r["frame"], r["tool"], r["params"]] for r in rows],
    )


def compare():
    evidence = results()
    assert evidence == read(HERE / "results.json")
    selected = read(HERE / "selection.json")
    ids = read(HERE / "identity.json")
    assert selected["machine"] == "Mac" and selected["previous"] == ids["installed"]
    assert (
        selected["puzzles_sha256"]
        == sha256((HERE / "results.json").read_bytes()).hexdigest()
    )
    roster = (HERE / "public-games.json").is_file()
    assert roster == evidence["qualifies_for_roster"]
    passed = False
    if roster:
        from public_games import report

        circuit = report()
        assert circuit == read(HERE / "public-games.json")
        assert (
            selected["public_games_sha256"]
            == sha256((HERE / "public-games.json").read_bytes()).hexdigest()
        )
        passed = all(g["qualifies"] for g in circuit.values())
    assert selected["selected"] == (ids["trial"] if passed else ids["installed"])
    outcome = {
        "puzzles_qualified": roster,
        "public_circuit_qualified": passed,
        "selected": selected["selected"],
    }
    if passed:
        assert selected["active_source_rebuild"] == ids["trial"]
        tests = (HERE / "mac-tests.txt").read_bytes()
        assert sha256(tests).hexdigest() == selected["active_tests_sha256"]
        assert b"Ran 445 tests" in tests and tests.rstrip().endswith(b"OK")
        active = score(HERE / "selected-check", ids["trial"])
        reference = evidence["boards"]["2"]["trial"]
        streams = trace(HERE / "board-2-trial"), trace(HERE / "selected-check")
        counts = [
            sum(a == b for a, b in zip(left, right, strict=True))
            for left, right in zip(*streams, strict=True)
        ]
        outcome["selected_run"] = dict(
            score=active, matched_pictures=counts[0], matched_controls=counts[1]
        )
        assert active == reference and counts[1] == 299
    return outcome


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true")
    outcome = compare()
    if cli.parse_args().check:
        assert outcome == read(HERE / "decision.json")
    print(json.dumps(outcome, indent=2))
