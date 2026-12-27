"""Replay every response and record each flower turn after an empty round trip."""
from argparse import ArgumentParser
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "flower-detour"))
from restore import restore


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("host", choices=["mac", "ubuntu"])
    cli.add_argument("assets", type=Path)
    cli.add_argument("work", type=Path)
    cli.add_argument("--packages", type=Path)
    restore(**vars(cli.parse_args()), study_dir=HERE, watch_return=True)
