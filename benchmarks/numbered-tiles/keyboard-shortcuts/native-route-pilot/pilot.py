"""Play or independently recount a first-attempt pair in the practice organizer."""

import argparse
import json
import sys
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
CASES = {"known": (4, 4, 982643, "gap", 90), "unseen": (4, 4, 596243, "tile", 90)}


def complete(row):
    return (
        row["clean_clock"]
        and row["turns"] == 449
        and row["camera_frames"] == 1796
        and row["clean_observed_receipts"] == 448
        and row["final"] == [*range(1, 16), 0]
        and row["consecutive_solved_readings"] >= 2
        and row["won_s"] is not None
        and not any(
            row[k]
            for k in (
                "faults",
                "dropped",
                "refused",
                "changed_after_win",
                "unreadable_after_win",
                "missing_camera_frames",
            )
        )
    )


def run(args, *, cases=CASES, selected_first=("known",)):
    sys.path.insert(0, str(args.keyboard))
    from experiment import export, measure, play

    games = args.root / "games"
    output = args.root / "evidence"
    output.mkdir(parents=True, exist_ok=True)
    if not args.recount:
        if not args.trial or not args.upstream:
            raise ValueError(
                "The live pair needs a candidate and the original Fifteen game."
            )
        if any(
            (games / (args.case + "-" + role)).exists()
            for role in ("selected", "trial", "reference")
        ):
            raise FileExistsError(
                "Choose a new game directory. The first attempts are retained."
            )
        order = (
            ("selected", "trial")
            if args.case in selected_first
            else ("trial", "selected")
        )
        for role in (*order, "reference"):
            play(
                games,
                args.upstream,
                args.kit,
                args.trial if role == "trial" else args.selected,
                args.case,
                role,
                cases=cases,
                study=HERE,
            )
        export(games, args.case, output / (args.case + ".tar.gz"))
    report = measure(
        games,
        args.case,
        args.kit,
        args.selected / "installed",
        output / args.case,
        cases=cases,
        study=HERE,
    )
    for role, row in report["runs"].items():
        turns = [
            json.loads(line)
            for line in (games / (args.case + "-" + role) / "game/turns.jsonl")
            .read_bytes()
            .splitlines()
        ]
        elapsed = [turn["relay_ms"] for turn in turns]
        row["maximum_reply_ms"] = max(elapsed)
        row["median_reply_ms"] = median(elapsed)
        row["complete"] = complete(row)
    report["passed"] = report["identical_opening"] and all(
        row["complete"] for row in report["runs"].values()
    )
    score = output / args.case / "result.json"
    score.write_text(json.dumps(report, indent=2) + "\n")
    for role, row in report["runs"].items():
        print(
            role,
            row["confirmed_swaps"],
            row["won_s"],
            row["turns"],
            row["complete"],
            flush=True,
        )
    if not report["passed"]:
        raise SystemExit("The first-attempt scorecard records an incomplete game.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("case", choices=CASES)
    cli.add_argument("root", type=lambda s: Path(s).resolve())
    cli.add_argument(
        "--keyboard", type=lambda s: Path(s).resolve(), default=HERE.parent
    )
    for key in ("kit", "selected", "upstream", "trial"):
        cli.add_argument(
            "--" + key,
            type=lambda s: Path(s).resolve(),
            required=key in ("kit", "selected"),
        )
    cli.add_argument("--recount", action="store_true")
    run(cli.parse_args())
