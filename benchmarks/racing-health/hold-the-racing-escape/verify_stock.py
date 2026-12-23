"""Check the candidate's packaged tests and replay the other three recorded public games."""

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json
import os
import re
import subprocess
import sys

from experiment import HERE, read


def check(root, stock, kit):
    data = read(HERE / "compatibility.json")
    player = root / "pins/camera-target/player"
    assert (
        sha256(player.with_suffix(".ipynb").read_bytes()).hexdigest()
        == data["notebook"]
    )
    env = {**os.environ, "PYTHONPATH": str(kit)}
    run = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests"],
        cwd=player,
        env=env,
        stderr=subprocess.STDOUT,
        stdout=subprocess.PIPE,
        text=True,
        check=True,
    )
    count = re.search(r"^Ran (\d+) tests? in", run.stdout, re.MULTILINE)
    assert (
        count
        and int(count[1]) == data["packaged_tests"]
        and run.stdout.rstrip().endswith("OK")
    )
    for name, v in data["other_public_recordings"].items():
        race = stock / name / "players" / (name + "-" + v["role"])
        assert (
            read(race / "practice.json")["notebook_sha256"]
            == read(HERE / "builds.json")["selected-target"]["notebook"]
        )
        replay = json.loads(
            subprocess.check_output(
                [
                    sys.executable,
                    HERE / "compare.py",
                    "camera-target",
                    race,
                    player,
                    kit,
                ]
            )
        )
        assert (
            replay["turns"] == v["decisions"]
            and len(replay["changes"]) == v["different"] == 0
        )
    print(
        f"{count[1]} tests and {sum(v['decisions'] for v in data['other_public_recordings'].values())} decisions reproduced."
    )


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for n in ("root", "stock", "kit"):
        cli.add_argument(n, type=Path)
    a = cli.parse_args()
    check(a.root.resolve(), a.stock.resolve(), a.kit.resolve())
