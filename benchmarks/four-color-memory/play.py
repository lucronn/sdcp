"""Play the released notebook or the frozen first-answer participant on one seed."""
from argparse import ArgumentParser
import json
from pathlib import Path
import subprocess
import sys

from stage import PAD_CONTROLS

HERE = Path(__file__).resolve().parent
CASES = {"a": ("2026-12-22", "memory-wheel-a"), "b": ("2027-01-07", "memory-wheel-b")}


def run(source, kit, notebook, output, case, first_answer):
    game = json.loads((kit / "games.json").read_bytes())["games"]["wheel"]
    if game["controls"] != PAD_CONTROLS or game["published"]:
        raise ValueError("The corrected anonymous brief is required")
    day, salt = CASES[case]
    minutes = ".2" if first_answer else ".5"
    subprocess.run([sys.executable, HERE.parent / "unfamiliar-paddle/play.py", source, kit,
                    notebook, output, "wheel", "--day", day, "--seed-salt", salt,
                    "--minutes", minutes], check=True)
    feed = json.loads((output / "pictures.json").read_bytes())
    if feed[0]["info"]["controls"] != PAD_CONTROLS:
        raise ValueError("Delivered brief differs from registration")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source", "kit", "notebook", "output"):
        cli.add_argument(name, type=Path)
    cli.add_argument("case", choices=CASES)
    cli.add_argument("--first-answer", action="store_true")
    args = cli.parse_args()
    run(args.source, args.kit, args.notebook, args.output, args.case, args.first_answer)
