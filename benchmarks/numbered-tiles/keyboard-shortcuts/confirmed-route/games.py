"""Play the frozen notebook pair or recount a published pair of original cameras."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
KEYBOARD = HERE.parent
sys.path.insert(0, str(KEYBOARD))
from experiment import export, measure, play

CASES = {
    "development": (4, 4, 596243, "tile", 90),
    "fresh-gap": (4, 4, 713986, "gap", 90),
    "fresh-tile": (4, 4, 462817, "tile", 90),
}


def play_pair(case, root, kit, selected, candidate, upstream):
    games = root / "games"
    order = ("trial", "selected") if case == "fresh-gap" else ("selected", "trial")
    if any((games / f"{case}-{role}").exists() for role in (*order, "reference")):
        raise FileExistsError("Use a new destination to retain every first attempt")
    for role in (*order, "reference"):
        package = candidate if role == "trial" else selected
        play(games, upstream, kit, package, case, role, cases=CASES, study=HERE)
    export(games, case, root / (case + ".tar.gz"))


def recount(case, root, kit, source):
    sys.path.insert(0, str(KEYBOARD / "native-route-pilot"))
    from pilot import complete
    score = measure(root / "games", case, kit, source, root / case, cases=CASES, study=HERE)
    for role, row in score["runs"].items():
        game = root / "games" / f"{case}-{role}" / "game"
        rows = [json.loads(line) for line in (game / "turns.jsonl").read_bytes().splitlines()]
        row["complete"] = complete(row)
        row["maximum_reply_ms"] = max(turn["relay_ms"] for turn in rows)
        row["replies_over_200_ms"] = sum(turn["relay_ms"] > 200 for turn in rows)
        row["swaps_sha256"] = sha256((root / case / (role + "-swaps.json")).read_bytes()).hexdigest()
    score["passed"] = score["identical_opening"] and all(row["complete"] for row in score["runs"].values())
    (root / case / "result.json").write_text(json.dumps(score, indent=2) + "\n")
    return score


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("case", choices=CASES)
    for name in ("root", "kit", "selected"):
        cli.add_argument(name, type=lambda s: Path(s).resolve())
    cli.add_argument("--candidate", type=lambda s: Path(s).resolve())
    cli.add_argument("--upstream", type=lambda s: Path(s).resolve())
    args = cli.parse_args()
    if bool(args.candidate) != bool(args.upstream):
        cli.error("Supply both --candidate and --upstream for live play")
    if args.candidate:
        play_pair(args.case, args.root, args.kit, args.selected, args.candidate, args.upstream)
    result = recount(args.case, args.root, args.kit, args.selected / "installed")
    for role, row in result["runs"].items():
        print(role, row["confirmed_swaps"], row["won_s"], row["complete"], flush=True)
    if not result["passed"]:
        raise SystemExit("Incomplete picture or input evidence")
