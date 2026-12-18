"""Install the released staircase participant from a completed first four-game circuit."""

import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "maze-title-screen"))
from select_title import install_verified


def select(project, notebook, proof, run, host, dry_run):
    ids = json.loads((proof / "identity.json").read_bytes())
    evidence = proof / "outcome.json"
    decision = json.loads(evidence.read_bytes())
    required = {
        "march_higher_peak",
        "march_identical_start_gained_a_turn",
        "all_issued_stairs_verified",
        "september_peak_preserved",
        "september_average_preserved",
        "both_four_game_circuits_complete",
    }
    assert decision["qualified"] and decision["notebook"] == ids["candidate"]
    assert set(decision["criteria"]) == required and all(decision["criteria"].values())
    assert set(decision["circuits"]) == {"mac", "linux"}
    for name, circuit in decision["circuits"].items():
        assert (
            circuit["notebook"] == ids["candidate"]
            and circuit["source"] == ids["candidate_agent"]
        )
        assert (
            circuit["clean"]
            and circuit["decision_count"] == circuit["scheduled"] == 296
        )
        assert decision["project_tests"][name] > 0
    return install_verified(
        project,
        notebook,
        ids,
        evidence,
        run,
        host,
        dry_run,
        decision["project_tests"][host],
        "maze-start-and-stairs",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for key in ("project", "notebook", "proof", "run"):
        parser.add_argument(key, type=Path)
    parser.add_argument("host", choices=("mac", "linux"))
    parser.add_argument("--check", action="store_true")
    a = parser.parse_args()
    print(
        json.dumps(
            select(a.project, a.notebook, a.proof, a.run, a.host, a.check), indent=2
        )
    )
