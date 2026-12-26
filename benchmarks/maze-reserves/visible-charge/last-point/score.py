"""Score the paired notebooks on the same worker that retained their original practice cameras."""

from argparse import ArgumentParser
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from outcomes import compare, read, save

if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("case", choices=read(HERE / "study.json")["days"])
    args = cli.parse_args()
    root = args.root.resolve()
    for role in ("trial", "parent"):
        camera = root / "records" / role / "decisions.zst"
        if not camera.exists():
            camera.hardlink_to(root / "games" / role / "decisions.zst")
    package = root / "packages/trial"
    score = compare(
        args.case,
        root / "records",
        package,
        package / "kit",
        read(HERE / "study.json"),
        study_dir=HERE,
    )
    save(root / "evidence/score.json", score)
    print(
        args.case,
        score["eligible"],
        score["trial_minus_previous"],
        score["verified_pickups"],
    )
