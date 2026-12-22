"""Play one registered notebook and course. Keep the original SDK camera and organizer files."""

import argparse
import json
import subprocess
import sys
from hashlib import file_digest
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROTOCOL = json.loads((HERE / "protocol.json").read_bytes())


def play(source, kit, book, output, case, role):
    with book.open("rb") as data:
        if file_digest(data, "sha256").hexdigest() != PROTOCOL[role]:
            raise ValueError("Notebook does not match the registered trial")
    if output.exists():
        raise FileExistsError(output)
    cfg = PROTOCOL["cases"][case]
    subprocess.run(
        [
            sys.executable,
            HERE.parent / "unfamiliar-paddle/play.py",
            source,
            kit,
            book,
            output,
            "flight",
            "--minutes",
            str(PROTOCOL["game_seconds"] / 60),
            "--day",
            cfg["day"],
            "--seed-salt",
            cfg["salt"],
        ],
        check=True,
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ("source", "kit", "book", "output"):
        cli.add_argument(arg, type=Path)
    cli.add_argument("case", choices=PROTOCOL["cases"])
    cli.add_argument("role", choices=("previous", "trial", "lookahead"))
    args = cli.parse_args()
    play(args.source, args.kit, args.book, args.output, args.case, args.role)
