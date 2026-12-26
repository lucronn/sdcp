"""Fetch one first-game pair, replay both notebooks and compare the published scorecard."""
import argparse
from pathlib import Path
from score import HERE, QUAL, score
from restore_pair import restore_pair


def restore(host, case, assets, work, packages=None, archive_index=None):
    return restore_pair(host, case, assets, work, packages, study_dir=HERE, qualification=QUAL, scorer=score,
                        archive_index=archive_index)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("host", choices=("mac", "ubuntu"))
    cli.add_argument("case")
    cli.add_argument("assets", type=Path)
    cli.add_argument("work", type=Path)
    cli.add_argument("--packages", type=Path, help="Reuse two previously staged release packages")
    cli.add_argument("--index", type=Path, help="Use this verified full or compact release manifest")
    args = cli.parse_args()
    pair = restore(args.host, args.case, args.assets.resolve(), args.work.resolve(), args.packages, args.index)
    print(pair["date"], pair["eligible"], pair["trial_minus_selected"])
