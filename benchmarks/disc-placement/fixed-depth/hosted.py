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


def play(root, course):
    selected = root / "selected"
    stage(selected, notebook_release=read(HERE.parent / "release.json"))
    build = read(HERE.parent / "visible-brackets/dispatch/package.json")
    name = "dispatch-trial.ipynb"
    remote = "https://github.com/lucronn/sdcp/releases/download/reversi-visible-brackets/"
    trial = root / name
    trial.write_bytes(verified(fetch(remote + name), build["notebook"], name))
    books = {"release": selected / "sdcp-contest.ipynb", "trial": trial}
    case = "transfer" if course == "full_window" else course
    config = COURSES[case]
    kit = root / "game"
    stage_game(selected / "kit", root / "game.tar.gz", kit, case,
               viewport=[1000, 900] if course == "full_window" else None)
    evidence = root / "evidence"
    evidence.mkdir()
    for role in config["order"]:
        subprocess.run([sys.executable, BENCH / "unfamiliar-paddle/play.py",
                        selected / "source", kit, books[role], evidence / role, "placement",
                        "--minutes", "1", "--day", config["day"], "--seed-salt", config["salt"]],
                       check=True)
    scores = compare(evidence, course)
    (evidence / "results.json").write_text(json.dumps(scores, indent=2) + "\n")
    for name, row in scores.items():
        print(name, row["last_visible_count"], row["terminal"], row["turns"], flush=True)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("course", choices=("fixed_depth", "full_window"))
    args = cli.parse_args()
    play(args.root.resolve(), args.course)
