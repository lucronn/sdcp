"""Download a measured pair, validate its release digest and rescore its original game pictures."""
import argparse
import json
from pathlib import Path
from runpy import run_path
import tarfile

from games import CASES, HERE, recount


def read(path):
    return json.loads(path.read_bytes())


def reproduce(host, case, root):
    root.mkdir(parents=True, exist_ok=False)
    bench = HERE.parents[2]
    selected = root / "selected"
    prepare = run_path(str(bench / "submission-output/public-roster/hosted-linux/prepare.py"))["stage"]
    prepare(selected, notebook_release=read(HERE / "release.json"))
    (selected / "installed").symlink_to(selected / "source", target_is_directory=True)
    archives = read(HERE / "archives.json")
    download = run_path(str(bench / "maze-reserves/visible-charge/last-point/kaggle/records.py"))["require_asset"]
    cache = root / "downloads"
    cache.mkdir()
    name = f"{host}-{case}.tar.gz"
    file = download(cache, archives["release"], name, archives["files"])
    with tarfile.open(file) as archive:
        archive.extractall(root / "games", filter="data")
    result = recount(case, root, selected / "kit", selected / "installed")
    if result != read(HERE / "scores.json")[host][case]:
        raise ValueError("The fresh recount differs from the published scorecard")
    return {role: (row["confirmed_swaps"], row["won_s"]) for role, row in result["runs"].items()}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("host", choices=("mac", "ubuntu"))
    cli.add_argument("case", choices=CASES)
    cli.add_argument("destination", type=lambda s: Path(s).resolve())
    args = cli.parse_args()
    print(reproduce(args.host, args.case, args.destination))
