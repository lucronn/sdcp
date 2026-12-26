from argparse import ArgumentParser
from pathlib import Path
from score import HERE, QUAL, score
from restore_pair import restore_pair

if __name__ == "__main__":
    cli = ArgumentParser(description="Download and verify both full maze games against their published scorecard.")
    cli.add_argument("case")
    cli.add_argument("assets", type=Path)
    cli.add_argument("work", type=Path)
    args = cli.parse_args()
    result = restore_pair("ubuntu", args.case, args.assets.resolve(), args.work.resolve(), None,
                          study_dir=HERE, qualification=QUAL, scorer=score,
                          archive_index=HERE / ("ubuntu-" + args.case + "-index.json"))
    print(result["eligible"], result["trial_minus_selected"])
