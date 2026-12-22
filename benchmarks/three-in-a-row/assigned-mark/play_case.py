"""Play the registered side in the normal upstream game and archive the organizer camera."""
from argparse import ArgumentParser
from pathlib import Path
import json
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))
from stage import stage


def play(root, case, roles, registry=HERE / "cases.json"):
    settings = json.loads(registry.read_bytes())[case]
    dest = root / (case + "-kit")
    if not dest.exists():
        stage(root / "kit", root / "upstream.tar.gz", dest, "narrow" if case == "narrow" else "wide")
        catalog = dest / "games.json"
        data = json.loads(catalog.read_bytes())
        data["default_viewport"] = settings["size"]
        data["games"]["board"].update(description=settings["goal"], controls=settings["controls"])
        catalog.write_text(json.dumps(data, indent=2) + "\n")
    for role in roles or settings["order"]:
        run = root / (case + "-" + role)
        with run.with_suffix(".log").open("x") as log:
            cmd = [sys.executable, BENCH / "unfamiliar-paddle/play.py", root / role, dest,
                   root / (role + ".ipynb"), run, "board", "--day", settings["day"], "--seed-salt", settings["salt"],
                   "--minutes", str(settings["seconds"] / 60)]
            subprocess.run(cmd, check=True, cwd=root / role, stdout=log, stderr=subprocess.STDOUT)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("case", choices=("wide", "narrow", "original"))
    cli.add_argument("roles", nargs="*")
    cli.add_argument("--registry", type=Path, default=HERE / "cases.json")
    options = cli.parse_args()
    play(options.root.resolve(), options.case, options.roles, options.registry)
