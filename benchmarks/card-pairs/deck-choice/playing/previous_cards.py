"""Replay the new notebook on all original inputs from the earlier fruit and emoji games."""

import argparse
import json
import subprocess
import sys
import tarfile
from hashlib import file_digest, sha256
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
CARDS = HERE.parents[1]
BENCHMARK = CARDS.parent / "animated-number-merge/benchmark.py"


def replay(archives, sdk, worker):
    identity = json.loads((HERE / "identity.json").read_bytes())
    assert (
        sha256((worker / "card_pairs.py").read_bytes()).hexdigest()
        == identity["reader"]
    )
    assert sha256((worker / "agent.py").read_bytes()).hexdigest() == identity["agent"]
    result = {}
    for name in ("fresh-fruit-repair", "fresh-emoji-repair"):
        folder = CARDS / "rejections" / name
        receipt = json.loads((folder / "observations.json").read_bytes())
        source = archives / receipt["original"]["archive"]
        with source.open("rb") as stream:
            assert (
                file_digest(stream, "sha256").hexdigest()
                == receipt["original"]["sha256"]
            )
        with TemporaryDirectory() as temp:
            with tarfile.open(source) as archive:
                archive.extractall(temp, filter="data")
            response = subprocess.check_output(
                [
                    sys.executable,
                    str(BENCHMARK),
                    temp,
                    str(sdk),
                    "--worker",
                    str(worker),
                    "--compare-until-change",
                ]
            )
        result[name] = {
            "original": receipt["original"]["sha256"],
            **json.loads(response),
        }
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("archives", "sdk", "worker"):
        parser.add_argument(name, type=Path)
    print(json.dumps(replay(**vars(parser.parse_args())), indent=2))
