"""Verify the four organizer clocks, every pilot control and the pictured health decisions."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "cap-stripe-time"))
from steering import replay

sys.path.insert(0, str(HERE.parent / "confirm-the-crash"))
from measure import measured_pair, read, verifier


def measure(root):
    builds = read(HERE / "builds.json")
    schedule = read(HERE / "courses.json")["primary"]
    labels = read(HERE / "score-labels.json")
    roads = {}
    for index, (name, seed) in enumerate(schedule.items()):
        order = "release" if index % 2 else "trial"
        row = measured_pair(root / "roads", root / "repeat", HERE, name, (seed, 120, order), builds, labels)
        folder = root / ("repeat" if "original_clock" in row else "roads") / name
        evidence = replay(folder / (name + "-trial"), include_car=True, health_aware=True)
        rejected = evidence["over_budget"]
        assert row["first_different_control"] == (rejected[0]["frame"] if rejected else None)
        row["steering"] = evidence
        old, new = row["release"], row["trial"]
        target_points = 374 if name == "height1" else old["best_life"]
        allowed_crashes = 1 if name == "height1" else old["crashes"]
        row["passed"] = new["best_life"] >= target_points and new["crashes"] <= allowed_crashes
        roads[name] = row
    assert len({row["release"]["layout"] for row in roads.values()}) == len(roads) == 4
    totals = {
        r: {
            k: sum(row[r][k] for row in roads.values())
            for k in ("best_life", "crashes", "turns", "camera_frames")
        }
        for r in ("release", "trial")
    }
    return dict(
        roads=roads, totals=totals, passed_four_known_roads=all(p["passed"] for p in roads.values())
    )


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("kit", type=Path)
    parser.add_argument("--restore", type=Path, help="directory of downloaded release assets")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.restore:
        verifier.restore_archives(args.restore, args.root, read(HERE / "archives.json"))
    sys.path[:0] = [str(args.candidate.resolve()), str(args.kit.resolve())]
    import agent

    assert (
        sha256(Path(agent.__file__).read_bytes()).hexdigest()
        == read(HERE / "builds.json")["trial"]["agent"]
    )
    results = measure(args.root.resolve())
    if args.restore or args.check:
        assert results == read(HERE / "results.json")
    else:
        (HERE / "results.json").write_text(json.dumps(results, indent=2) + "\n")
    print(results["totals"], results["passed_four_known_roads"])
