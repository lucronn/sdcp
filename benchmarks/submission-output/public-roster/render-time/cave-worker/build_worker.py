"""Use the same guest mounts and account as the previous offline stock rehearsal."""

import argparse
from pathlib import Path

HERE = Path(__file__).resolve().parent


def build(body="storage_trials.sh"):
    original = (HERE.parent / "worker.sh").read_text()
    before, marker, _ = original.partition("as_player /usr/bin/python3 -c ")
    if not marker or not before.endswith("}\n"):
        raise ValueError("Unexpected worker setup")
    return before + (HERE / body).read_text()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    with parser.parse_args().output.open("x") as stream:
        stream.write(build())
