"""Compare both native timing runs with the original visible moves and final camera."""

from argparse import ArgumentParser
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from audit import assess, read
from collect_hosted import fetch


def collect(root, run, previous, study=HERE):
    api = f"repos/lucronn/sdcp/actions/runs/{run}"
    status = json.loads(subprocess.check_output(["gh", "api", api]))
    if status["conclusion"] != "success":
        raise ValueError("The timing workflow has not completed successfully")
    assets = json.loads(subprocess.check_output(["gh", "api", api + "/artifacts"]))["artifacts"]
    receipts = {}
    results = {}
    for name in ("row", "column"):
        (asset,) = [a for a in assets if a["name"] == "clipped-" + name]
        evidence, receipts[name] = fetch(root, run, name, asset, study=study)
        # The collector's archive names are reused by the workflow. Publish this revision separately.
        receipts[name]["url"] = (
            f"https://github.com/lucronn/sdcp/releases/download/reversi-visible-brackets/{study.name}-{name}.tar.zst"
        )
        original = read(HERE.parent / (name + "-trial.json"))
        rows = {}
        for attempt in ("trial", "trial-repeat"):
            old = original[attempt]
            record = assess(evidence / attempt, name, "trial", study=study)
            old_turns = [
                json.loads(l)
                for l in (previous / name / "evidence" / attempt / "turns.jsonl")
                .read_bytes()
                .splitlines()
            ]
            new_turns = [
                json.loads(l)
                for l in (evidence / attempt / "turns.jsonl").read_bytes().splitlines()
            ]
            full = (
                record["turns"] == 299
                and record["frames"] == 1196
                and not any(record[k] for k in ("errors", "dropped", "refused", "relaunches"))
            )
            before = old_turns[0]["relay_ms"]
            after = new_turns[0]["relay_ms"]
            moves = [c["cell"] for c in record["clicks"]]
            same = moves == [c["cell"] for c in old["clicks"]]
            verified = (
                len(moves) == record["confirmed"]
                and record["proven_replies_before_next_click"] == len(moves) - 1
            )
            same_board = record["last_image"] == old["last_image"]
            rows[attempt] = dict(
                previous_first_ms=before,
                first_ms=after,
                previous_steps=old["turns"],
                previous_second_observation=old_turns[1]["frame"],
                received_at_frame=new_turns[1]["previous"]["received_frame"],
                second_observation=new_turns[1]["frame"],
                steps=record["turns"],
                frames=record["frames"],
                errors=record["errors"],
                dropped=record["dropped"],
                refused=record["refused"],
                confirmed=record["confirmed"],
                same_move_sequence=same,
                unchanged_final_camera=same_board,
                start_image=record["first_image"],
                last_image=record["last_image"],
                passed=full and verified and same and same_board and after < 180,
            )
        results[name] = rows
    (study / "linux-openings.json").write_text(json.dumps(results, indent=2) + "\n")
    (study / "hosted-archives.json").write_text(json.dumps(receipts, indent=2) + "\n")
    return results


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("run", type=int)
    cli.add_argument("previous", type=Path)
    cli.add_argument("--study", choices=("fast", "dispatch"), default="fast")
    args = cli.parse_args()
    args.root.mkdir(parents=True, exist_ok=True)
    print(collect(args.root, args.run, args.previous, HERE.parent / args.study))
