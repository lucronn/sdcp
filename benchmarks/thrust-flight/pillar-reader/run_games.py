"""Play the frozen notebooks in first-attempt order through the public practice gateway."""

from argparse import ArgumentParser
from hashlib import file_digest
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
FLIGHT = HERE.parent
PROTOCOL = json.loads((HERE / "protocol.json").read_bytes())
sys.path.insert(0, str(FLIGHT / "single-opening"))
from play import check_kit


def digest(path):
    with path.open("rb") as handle:
        return file_digest(handle, "sha256").hexdigest()


def play(source, kits, organizer, books, output):
    assert digest(organizer) == PROTOCOL["organizer"]
    notebooks = {
        "released": books / "sdcp-contest.ipynb",
        "trial": books / "trial.ipynb",
    }
    for role, notebook in notebooks.items():
        assert digest(notebook) == PROTOCOL[role]
    output.mkdir()
    for case, roles in (("B", ("released", "trial")), ("E", ("trial", "released"))):
        config = PROTOCOL["cases"][case]
        kit = kits / "kit-B"
        check_kit(kit, organizer, config)
        for role in roles:
            folder = output / (case + "-" + role)
            with folder.with_suffix(".log").open("x") as log:
                subprocess.run(
                    [
                        sys.executable,
                        FLIGHT.parent / "unfamiliar-paddle/play.py",
                        source,
                        kit,
                        notebooks[role],
                        folder,
                        "flight",
                        "--minutes",
                        ".75",
                        "--day",
                        config["day"],
                        "--seed-salt",
                        config["salt"],
                    ],
                    cwd=source,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    check=True,
                )
            print("Finished", folder.name, flush=True)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source", "kits", "organizer", "books", "output"):
        cli.add_argument(name, type=lambda arg: Path(arg).resolve())
    play(**vars(cli.parse_args()))
