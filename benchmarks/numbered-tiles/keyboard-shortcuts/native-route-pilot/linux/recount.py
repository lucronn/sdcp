"""Download and independently rescore the original Ubuntu cameras for one four-by-four game pair."""

import sys
import tarfile
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path

from run import BENCH, CASES, HERE, PILOT, asset, play_case, read


def recount(case, root):
    root.mkdir(parents=True, exist_ok=False)
    prepare = run_path(
        str(BENCH / "submission-output/public-roster/hosted-linux/prepare.py")
    )["stage"]
    selected = root / "selected"
    prepare(selected, notebook_release=read(PILOT / "release.json"))
    (selected / "installed").symlink_to(selected / "source", target_is_directory=True)
    archive = asset(root / "cache", HERE, "linux-qualification-" + case + ".tar.gz")
    with tarfile.open(archive) as raw:
        raw.extractall(root / "games", filter="data")
    sys.path.insert(0, str(PILOT))
    play_case(root, case, selected, None, selected / "kit", recount=True)
    actual = read(root / "evidence" / case / "result.json")
    if actual != read(HERE / "scores.json")[case]:
        raise ValueError("The original cameras did not reproduce the published result")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("case", choices=CASES)
    cli.add_argument("root", type=lambda s: Path(s).resolve())
    a = cli.parse_args()
    recount(a.case, a.root)
