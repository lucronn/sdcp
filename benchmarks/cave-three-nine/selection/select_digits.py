"""Install the exact notebook and independent observer after the two-host qualification."""

import argparse
import json
import sys
from hashlib import sha256
from pathlib import Path

SHARED = Path(__file__).resolve().parents[2] / "maze-title-screen"
sys.path.append(str(SHARED))
from select_title import install_verified


def select(project, root, host, dry_run):
    ids = json.loads((root / "identity.json").read_bytes())
    result = json.loads((root / "results.json").read_bytes())
    assert result["identity"] == ids and result["qualified"]
    assert result["optics"]["correct"] == {"agent": [48, 101], "observer": [48, 101]}
    for h in result["hosts"].values():
        assert h["complete_clean_games"] and h["maintained_outcomes"] and h["tests"] > 0
    pair = result["hosts"][host]
    assert all(value["turns"] == 149 for value in pair["circuit"].values())
    assert pair["parent"]["turns"] == pair["candidate"]["turns"] == 299
    obs = (root / "candidate-project/cave_practice_digits.py").read_bytes()
    assert sha256(obs).hexdigest() == ids["candidate_observer"]
    ids.update(selected=ids["parent"], selected_agent=ids["parent_agent"])
    return install_verified(
        project,
        root / "candidate.ipynb",
        ids,
        root / "results.json",
        root / pair["circuit_run"],
        host,
        dry_run,
        pair["tests"],
        "cave-three-nine",
        game_seconds=30,
        extra_sources={
            "cave_practice_digits.py": (
                ids["parent_observer"],
                ids["candidate_observer"],
                obs,
            )
        },
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("project", type=Path)
    p.add_argument("root", type=Path)
    p.add_argument("host", choices=("mac", "linux"))
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    print(json.dumps(select(args.project, args.root, args.host, args.check), indent=2))
