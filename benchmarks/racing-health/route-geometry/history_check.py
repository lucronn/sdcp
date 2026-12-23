"""Check the candidate against the original controls from the 46-road release corpus."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from replay import HERE, HEALTH, IDS, read, save

CONTEST = HEALTH.parent / "rotating-hexagon/contest"
sys.path.insert(0, str(CONTEST))
from history import PRIOR, replay_road


def verify(players, local=None):
    source = players / "trial"
    assert (
        sha256((source / "agent.py").read_bytes()).hexdigest() == IDS["trial"]["agent"]
    )
    assert (
        sha256((players / "trial.ipynb").read_bytes()).hexdigest()
        == IDS["trial"]["notebook"]
    )
    references = read(CONTEST / "racing-history.json")
    archive_groups = read(PRIOR / "archives.json")
    repeats = read(PRIOR / "repeats.json")
    jobs = []
    for group in ("primary", "remaining", "unseen"):
        for name in read(PRIOR / (group + ".json"))["roads"]:
            attempt = group + "-repeat" if name in repeats.get(group, ()) else group
            archive = archive_groups[attempt][name]
            assert archive["sha256"] == references["roads"][name]["archive"]
            jobs.append((attempt, name, archive, source, players / "kit", local))
    with ProcessPoolExecutor(2) as pool:
        roads = dict(pool.map(replay_road, jobs))
    assert len(roads) == len(jobs) == 46
    assert roads == references["roads"]
    assert all(not r["changed"] for r in roads.values())
    total = sum(r["controls"] for r in roads.values())
    assert total == references["controls"]
    return dict(
        notebook=IDS["trial"]["notebook"],
        roads=len(roads),
        matched=total,
        corpus="benchmarks/rotating-hexagon/contest/racing-history.json",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("players", type=Path)
    parser.add_argument("--local-archives", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result = verify(args.players.resolve(), args.local_archives)
    if args.check:
        assert result == read(HERE / "history.json")
    else:
        save(HERE / "history.json", result)
    print(result)
