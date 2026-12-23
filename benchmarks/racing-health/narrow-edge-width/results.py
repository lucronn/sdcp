"""Verify the registered learning and independent-road comparisons from the actual game packets."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

from trace import trace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "confirm-the-crash"))
from measure import PREVIOUS, earlier_layouts, read, road_groups, verifier
from stock import mac_circuit


def measure(root):
    previous = earlier_layouts()
    for path in (PREVIOUS, HERE.parent / "confirm-the-crash", HERE.parent / "cap-stripe-time"):
        for group in ("controls", "fresh"):
            previous.update(
                pair["release"]["layout"] for pair in read(path / "results.json")[group]["roads"].values()
            )
    result = road_groups(root, HERE, previous, "width_choices", trace)
    for group in ("controls", "fresh"):
        section = result[group]
        checks = section["checks"]
        for name, row in section["roads"].items():
            choices = row["width_choices"]["events"]
            changed = [e for e in choices if not e["kept_wider"]]
            assert row["first_different_control"] == (changed[0]["frame"] if changed else None)
            old, new = row["release"], row["trial"]
            if group == "controls":
                required = 374 if name == "height1" else old["best_life"]
                crashes = 1 if name == "height1" else old["crashes"]
                checks[str(row["seed"])] = new["best_life"] >= required and new["crashes"] <= crashes
        if group == "fresh":
            checks["points_held"] = (
                section["totals"]["trial"]["best_life"] >= section["totals"]["release"]["best_life"]
            )
            checks["exercised"] = bool(section["changed_steering"])
            checks["gain_on_a_changed_road"] = any(
                pair["trial"]["best_life"] > pair["release"]["best_life"]
                or pair["trial"]["crashes"] < pair["release"]["crashes"]
                for name, pair in section["roads"].items()
                if name in section["changed_steering"]
            )
        section["passed"] = all(checks.values())
    return result


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for key in ("root", "candidate", "kit"):
        parser.add_argument(key, type=Path)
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
    openings = mac_circuit(args.root.resolve(), read(HERE / "builds.json"))
    for filename, evidence in (("results.json", results), ("mac-openings.json", openings)):
        path = HERE / filename
        if args.restore or args.check:
            assert evidence == read(path), path
        else:
            path.write_text(json.dumps(evidence, indent=2) + "\n")
    for name in ("controls", "fresh"):
        print(name, results[name]["totals"], results[name]["checks"])
