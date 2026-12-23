"""Reconstruct the selected racer's 46 original road histories with this exact trial."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
CONTEST = HERE.parent / "contest"
sys.path.insert(0, str(CONTEST))
from history import compare, read


def replay(players, archives):
    expected = read(HERE / "builds.json")["trial"]
    source = players / "trial"
    for path, digest in [
        (players / "trial.ipynb", expected["notebook"]),
        (source / "hexagon.py", expected["hexagon"]),
    ]:
        assert sha256(path.read_bytes()).hexdigest() == digest
    result = compare(source, players / "kit", archives, agent_sha256=expected["agent"])
    assert result == read(CONTEST / "racing-history.json")
    return dict(
        notebook=expected["notebook"],
        roads=len(result["roads"]),
        controls=result["controls"],
        changed=result["changed"],
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("players", type=Path)
    parser.add_argument("--local-archives", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    report = replay(args.players.resolve(), args.local_archives)
    if args.check:
        assert report == read(HERE / "road-history.json")
    else:
        (HERE / "road-history.json").write_text(json.dumps(report, indent=2) + "\n")
    print(report)
