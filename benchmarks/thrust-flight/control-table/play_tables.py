"""Play the frozen notebooks serially with the two registered control tables."""

from argparse import ArgumentParser
from hashlib import file_digest
import json
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
FLIGHT = HERE.parent
PINS = json.loads((HERE / "protocol.json").read_bytes())
sys.path.insert(0, str(FLIGHT / "single-opening"))
from play import check_kit


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def run(args, source, log):
    with log.open("x") as out:
        subprocess.run(
            [sys.executable, *args],
            cwd=source,
            stdout=out,
            stderr=subprocess.STDOUT,
            check=True,
        )


def play(source, original_kit, organizer, released, trial, output):
    assert digest(organizer) == PINS["organizer"]
    books = {"released": released, "trial": trial}
    assert all(digest(book) == PINS[role] for role, book in books.items())
    output.mkdir()
    prose = json.loads((FLIGHT / "protocol.json").read_bytes())["cases"]["B"]
    check_kit(original_kit, organizer, prose)
    cases = {**PINS["cases"], "P": prose}
    kits = {"P": original_kit}
    for case, config in PINS["cases"].items():
        kit = output / ("kit-" + case)
        shutil.copytree(original_kit, kit, ignore=shutil.ignore_patterns("__pycache__"))
        manifest = kit / "games.json"
        game = json.loads(manifest.read_bytes())
        item = game["games"]["flight"]
        item.update({key: config[key] for key in ("description", "controls")})
        manifest.write_text(json.dumps(game, indent=2) + "\n")
        check_kit(kit, organizer, config)
        kits[case] = kit
    games = output / "games"
    games.mkdir()
    for case, role in (
        ("B", "released"),
        ("B", "trial"),
        ("E", "trial"),
        ("E", "released"),
        ("P", "trial"),
    ):
        config = cases[case]
        dest = games / (case + "-" + role)
        run(
            [
                FLIGHT.parent / "unfamiliar-paddle/play.py",
                source,
                kits[case],
                books[role],
                dest,
                "flight",
                "--minutes",
                ".75",
                "--day",
                config["day"],
                "--seed-salt",
                config["salt"],
            ],
            source,
            dest.with_suffix(".log"),
        )
        print("Finished", dest.name, flush=True)
    run(
        [
            "practice_notebook.py",
            trial,
            output / "stock",
            "--official",
            organizer,
            "--games",
            "all",
            "--minutes",
            ".5",
            "--practice-date",
            "2026-07-23",
            "--reuse-tool-catalog",
            "--hash-frames",
        ],
        source,
        output / "stock.log",
    )
    print("Finished four stock games", flush=True)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("source", "original_kit", "organizer", "released", "trial", "output"):
        parser.add_argument(name, type=lambda p: Path(p).resolve())
    play(**vars(parser.parse_args()))
