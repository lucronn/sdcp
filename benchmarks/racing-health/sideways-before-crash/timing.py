"""Check the two-minute clocks, isolated replies, accepted keys and photographed life scores."""

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import sys

from choices import CASES, HERE, ROAD, SEED, registered
from experiment import read
from score import inspect_race
from paired_lives import compare_attempts, life_end, pictured_window
from pair import save


def folders(root):
    repeats = read(HERE / "repeats.json") if (HERE / "repeats.json").is_file() else []
    for name in CASES:
        yield "first", name, root / "first" / name
        if name in repeats:
            yield "repeat", name, root / "repeat" / name


def measure(root, original, parent, kit):
    sys.path[:0] = [str(parent), str(kit)]
    import agent
    from race_score import read_race_score

    builds = read(HERE / "builds.json")
    assert (
        sha256(Path(agent.__file__).read_bytes()).hexdigest()
        == builds["control"]["agent"]
    )
    labels = read(HERE / "labels.json")
    targets = read(HERE / "choices.json")
    assert registered(original) == targets
    baseline = inspect_race(
        original.parent,
        "release",
        builds["control"],
        labels,
        agent,
        read_race_score,
        road=ROAD,
        seed=SEED,
    )
    assert (
        baseline["complete"]
        and baseline["cards"] == [209, 208]
        and baseline["crash_frames"] == [758, 1517]
    )
    return compare_attempts(
        original, baseline, builds, labels, targets, folders(root), ROAD, SEED, agent, read_race_score,
    )


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for k in ("root", "original", "parent", "kit"):
        parser.add_argument(k, type=Path)
    parser.add_argument("--check", action="store_true")
    a = parser.parse_args()
    result = measure(
        a.root.resolve(), a.original.resolve(), a.parent.resolve(), a.kit.resolve()
    )
    if a.check:
        assert result == read(HERE / "measurements.json")
    else:
        save(HERE / "measurements.json", result)
    print("All three runs comparable:", result["comparable"])
    for name, key in result["selected_attempts"].items():
        row = result["attempts"][key]
        print(name, row["eligible"], row.get("life"), row["crash_frames"], row["best"])
