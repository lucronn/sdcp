"""Compare the selected notebook's four stock clocks with the preceding full rehearsal."""
from argparse import ArgumentParser
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
BENCHMARKS = HERE.parents[2]
HOSTED = BENCHMARKS / "submission-output/public-roster/hosted-linux"
EARLIER = BENCHMARKS / "pictured-minefield/responsive-grid/stock-clock"
sys.path.insert(0, str(EARLIER))
from cadence import analyze


def compare(folder, earlier_folder, archives):
    verify_archive = runpy.run_path(str(HOSTED / "check.py"))["verify_archive"]
    if set(archives) != {"aarch64", "x86_64"}:
        raise ValueError("Both native host archives are required")
    result = {}
    for arch, digests in sorted(archives.items()):
        def restore(root, role):
            return verify_archive(root / f"stock-{arch}.zip", digests[role], arch, root / "inputs.json")

        previous, _ = restore(earlier_folder, "earlier")
        current, details = restore(folder, "selected")
        cadence = analyze(details)
        rows = []
        for old, new in zip(previous["full"]["games"], current["full"]["games"], strict=True):
            name = new["game"]
            assert (old["game"], old["seed"]) == (name, new["seed"])
            assert old["scheduled_decisions"] == new["scheduled_decisions"] == 2999
            delivery = cadence[name]
            assert new["legal_skips"] + new["other_applied"] == new["applied_replies"] == delivery["applied"]
            assert (delivery["applied"] + delivery["unfilled_at_end"]
                    + delivery["scheduled_after_end"] == new["scheduled_decisions"])
            rows.append({"game": name, "seed": new["seed"], "earlier_seconds": old["game_s"],
                         "earlier_applied_replies": old["applied_replies"], "selected": new, "delivery": delivery})
        assert len(rows) == 4
        result[arch] = {"machine": current["machine"], "source_archives": digests,
                        "notebook": current["notebook"], "earlier_notebook": previous["notebook"],
                        "saves": current["saves"], "participant": current["full"]["participant"],
                        "qualified": current["full"]["qualified"],
                        "qualified_games": sum(not row["selected"]["problems"] for row in rows),
                        "games": rows}
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--study", type=Path, default=HERE)
    cli.add_argument("--earlier", type=Path, default=EARLIER)
    cli.add_argument("--archives", type=Path)
    cli.add_argument("--check", type=Path)
    args = cli.parse_args()
    archives = args.archives or args.study / "archives.json"
    report = compare(args.study, args.earlier, json.loads(archives.read_bytes()))
    if args.check:
        assert report == json.loads(args.check.read_bytes())
        print("Both original host archives reproduce their full stock results.")
    else:
        print(json.dumps(report, indent=2, allow_nan=False))
