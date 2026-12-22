"""Score the first combined ten-minute July recording against the original full trial."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "river-edges/full-clock"), str(HERE.parent / "open-bays")]
from compare import compare
from finish import final_landing


def score(originals):
    first = originals / "full-onward-trial-july"
    game = originals / "full-packed-onward-july"
    pin = json.loads((HERE / "builds.json").read_bytes())["trial"]["notebook"]
    result = compare(first, game, reference_seconds=600, notebook=pin,
                     reference_notebook="2e50e591a98ef489e55d8edbcf83d1b8e5308074ab853f3b676dc74421a3b251",
                     course=("2027-07-23", "open-bays-jul23"))
    result["winning_landing"] = final_landing(game, result["observed_bay_changes"])
    landings = result["continuous_arrivals_before_first_banner"]
    bays = {r["bay"] for r in landings}
    result["passed"] = (len(bays) >= 3 and result["organizer_status"] == "ok" and
                        not any(result[k] for k in ("refused","dropped","callback_errors","action_errors")) and
                        result["acknowledged"] == result["expected_acknowledgments"])
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("originals", type=Path)
    cli.add_argument("--check", type=Path)
    args = cli.parse_args()
    result = score(args.originals)
    if args.check:
        assert result == json.loads(args.check.read_bytes())
        print("The two full July cameras reproduce the combined notebook scorecard.")
    else:
        print(json.dumps(result, indent=2))
