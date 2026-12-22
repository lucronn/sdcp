"""Run the registered released and trial notebooks as separate stock organizer games."""

from argparse import ArgumentParser
from hashlib import file_digest, sha256
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
PROTOCOL = json.loads((HERE / "protocol.json").read_bytes())


def digest(path):
    with path.open("rb") as body:
        return file_digest(body, "sha256").hexdigest()


def check_kit(kit, organizer, config):
    with ZipFile(organizer) as original:
        names = {
            n
            for n in original.namelist()
            if n.startswith(("gga/", "kaggle_evaluation/")) and not n.endswith("/")
        }
        for name in names:
            assert sha256(original.read(name)).hexdigest() == digest(kit / name), name
    game = json.loads((kit / "games.json").read_bytes())
    assert game["default_viewport"] == [800, 600] and game["default_minutes"] == 0.75
    (item,) = game["games"].values()
    assert not item["published"] and all(
        item[k] == config[k] for k in ("controls", "description")
    )
    assert digest(kit / "assets" / item["entry"]) == PROTOCOL["game"]


def play(source, kits, organizer, notebooks, games, cases):
    if digest(organizer) != PROTOCOL["organizer"]:
        raise ValueError("Unexpected organizer ZIP")
    books = {
        "released": notebooks / "sdcp-contest.ipynb",
        "trial": notebooks / "trial.ipynb",
    }
    assert all(digest(book) == PROTOCOL[role] for role, book in books.items())
    games.mkdir(exist_ok=True, parents=True)
    for case in cases:
        config = PROTOCOL["cases"][case]
        kit = kits / ("kit-" + (case if case in "ABC" else "B"))
        check_kit(kit, organizer, config)
        for role in ("released", "trial") if case in "BCE" else ("trial", "released"):
            folder = games / (case + "-" + role)
            if folder.exists():
                raise FileExistsError(folder)
            with (games / (folder.name + ".log")).open("x") as stream:
                subprocess.run(
                    [
                        sys.executable,
                        BENCH / "unfamiliar-paddle/play.py",
                        source,
                        kit,
                        books[role],
                        folder,
                        "flight",
                        "--minutes",
                        ".75",
                        "--day",
                        config["day"],
                        "--seed-salt",
                        config["salt"],
                    ],
                    check=True,
                    cwd=source,
                    stdout=stream,
                    stderr=subprocess.STDOUT,
                )
            print("Completed", folder.name, flush=True)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("source", "kits", "organizer", "notebooks", "games"):
        cli.add_argument(key, type=lambda s: Path(s).resolve())
    cli.add_argument("cases", nargs="+", choices=PROTOCOL["cases"])
    args = cli.parse_args()
    play(args.source, args.kits, args.organizer, args.notebooks, args.games, args.cases)
