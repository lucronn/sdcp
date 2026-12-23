"""Play the two published entrants from scratch on a complete independent board."""
from argparse import ArgumentParser
import json
from pathlib import Path
import subprocess
import sys

from review import compare, read

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
sys.path.insert(0, str(BENCH / "submission-output/public-roster/hosted-linux"))
from prepare import fetch, stage, verified
from stage import COURSES, stage as stage_game


def play(root, course, lookahead=False):
    selected = root / "selected"
    study = HERE / "lookahead" if lookahead else HERE.parent
    stage(selected, notebook_release=read(study / "release.json"))
    if lookahead:
        ids = read(study / "builds.json")
        build = ids["trial"]
        name, tag = "lookahead-trial.ipynb", "reversi-fixed-depth-comparison"
    else:
        ids = None
        build = read(HERE.parent / "visible-brackets/dispatch/package.json")
        name, tag = "dispatch-trial.ipynb", "reversi-visible-brackets"
    remote = f"https://github.com/lucronn/sdcp/releases/download/{tag}/"
    trial = root / name
    trial.write_bytes(verified(fetch(remote + name), build["notebook"], name))
    books = {"release": selected / "sdcp-contest.ipynb", "trial": trial}
    case = "transfer" if course == "full_window" else "fixed_depth"
    config = COURSES[case]
    salt = "discs-fixed-fresh-1" if course == "fixed_fresh" else config["salt"]
    kit = root / "game"
    stage_game(selected / "kit", root / "game.tar.gz", kit, case,
               viewport=[1000, 900] if course == "full_window" else None)
    evidence = root / "evidence"
    evidence.mkdir()
    for role in config["order"]:
        subprocess.run([sys.executable, BENCH / "unfamiliar-paddle/play.py",
                        selected / "source", kit, books[role], evidence / role, "placement",
                        "--minutes", "1", "--day", config["day"], "--seed-salt", salt],
                       check=True)
    scores = compare(evidence, course, ids)
    (evidence / "results.json").write_text(json.dumps(scores, indent=2) + "\n")
    for name, row in scores.items():
        print(name, row["last_visible_count"], row["terminal"], row["turns"], flush=True)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("course", choices=("fixed_depth", "full_window", "fixed_fresh"))
    cli.add_argument("--lookahead", action="store_true")
    args = cli.parse_args()
    play(args.root.resolve(), args.course, args.lookahead)
