"""Reconcile the selected notebook against the host-matched four public games."""

import json
from pathlib import Path
import re
import runpy
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent


def qualification():
    checker = runpy.run_path(str(BENCH / "pictured-toggle-puzzle/check_practice.py"))[
        "check"
    ]
    health = runpy.run_path(str(BENCH / "submission-output/submission_output.py"))[
        "participant_health"
    ]
    read = lambda path: json.loads(path.read_bytes())
    protocol, candidate = read(HERE / "protocol.json"), read(HERE / "landing.json")
    comparison = read(HERE / "landing-results.json")
    criteria = dict(
        original_failure=comparison["both_passed_failure_course"],
        independent_and_original=comparison["both_passed_transfer"],
    )
    hosts = {}
    for host in ("mac", "linux"):
        assert read(HERE / (host + "-public-exit.json")) == {
            "case": host + "-public",
            "exit": 0,
        }
        reference = BENCH / "decision-timing/decision-thread-gc" / host
        trial = HERE / (host + "-public")
        samples = []
        participant_clean = []
        for folder, identity in ((reference, protocol), (trial, candidate)):
            with TemporaryDirectory() as tmp:
                proof = Path(tmp) / "id.json"
                proof.write_text(
                    json.dumps(
                        dict(
                            candidate=identity["notebook"],
                            candidate_agent=identity["agent"],
                        )
                    )
                )
                samples.append(checker(folder, proof)["games"])
            participant_clean.append(health(folder / "server.log")["clean"])
        a, b = samples
        assert (
            set(a["games"])
            == set(b["games"])
            == {"blarglike", "off_line", "cavebots", "asteroid_capitalist"}
        )
        values = {
            game: [a["games"][game]["value"], b["games"][game]["value"]]
            for game in a["games"]
        }
        turns = [x["delivered"] for x in samples]
        count = int(
            re.search(
                r"Ran (\d+) tests in",
                (HERE / (host + "-landing-suite.txt")).read_text(),
            ).group(1)
        )
        criteria[host + "_delivery"] = all(participant_clean) and all(
            x["clean"] and x["delivered"] == 596 for x in samples
        )
        criteria[host + "_outcomes"] = all(new >= old for old, new in values.values())
        criteria[host + "_tests"] = count == 392 and (
            HERE / (host + "-landing-suite.txt")
        ).read_text().strip().endswith("OK")
        hosts[host] = dict(all_game_turns=turns, outcomes=values, tests=count)
    return dict(
        candidate=candidate["notebook"],
        criteria=criteria,
        hosts=hosts,
        selection_supported=all(criteria.values()),
    )


if __name__ == "__main__":
    print(json.dumps(qualification(), indent=2))
