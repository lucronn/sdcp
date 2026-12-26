"""Give both notebooks the same recorded square game and four starter games."""
from argparse import ArgumentParser
import gzip
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
STOCK = ("off_line", "blarglike", "cavebots", "asteroid_capitalist")


def read(path):
    return json.loads(path.read_bytes())


def compare(square, stock, kit, selected, trial, output, *, study=HERE, clicks=None):
    output.mkdir(parents=True)
    sys.path[:0] = [str(kit), str(selected / "installed")]
    suite = run_path(str(HERE.parents[1] / "submission-output/episode-boundaries/rehearse.py"))
    cameras = {game: (folder, steps) for game, folder, steps in suite["episodes"](stock)}
    _, folder, steps = next(suite["episodes"](square))
    cameras["square"] = folder, steps
    baseline, results = {}, {}
    if clicks is not None:
        _, folder, steps = next(suite["episodes"](clicks))
        cameras["clicks"] = folder, steps
    names = ("square", *STOCK) if clicks is None else ("square", "clicks", *STOCK)
    pins = {"selected": read(study / "release.json")["notebook"], "trial": read(study / "package.json")["notebook"]}
    for role, package in (("selected", selected), ("trial", trial)):
        book = package / "sdcp-contest.ipynb"
        if sha256(book.read_bytes()).hexdigest() != pins[role]:
            raise ValueError("The notebook differs from the registered player.")
        with suite["server"](package / "installed", kit, book, output / role) as (client, _):
            for name in names:
                path = output / f"{role}-{name}.jsonl.gz"
                with gzip.open(path, "wt") as ledger:
                    actions, score = suite["play"](client, cameras[name], ledger, expected=baseline.get(name))
                if role == "selected":
                    baseline[name] = actions
                else:
                    with gzip.open(path, "rt") as ledger:
                        observed = [(packet, action) for _, packet, _, action in map(json.loads, ledger)]
                    if len(observed) != score["turns"]:
                        raise ValueError("Incomplete trial decision record")
                    results[name] = dict(turns=score["turns"], matching_controls=score["matches_fresh"],
                                         first_difference=score["first_difference"],
                                         request_and_action_sha256=sha256(json.dumps(observed, separators=(",", ":")).encode()).hexdigest())
    (output / "controls.json").write_text(json.dumps(dict(notebooks=pins, games=results), indent=2) + "\n")
    if any(v["matching_controls"] != v["turns"] or v["turns"] != cameras[name][1]
           or (name != "clicks" and v["turns"] != (99 if name=="square" else 149))
           for name, v in results.items()):
        raise ValueError("A control differed. See controls.json.")
    print({name:v["matching_controls"] for name,v in results.items()})


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("square_camera", "stock_camera", "kit", "selected", "trial", "new_directory"):
        cli.add_argument(name, type=lambda s: Path(s).resolve())
    args = cli.parse_args()
    compare(args.square_camera, args.stock_camera, args.kit, args.selected, args.trial, args.new_directory)
