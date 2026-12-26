"""Rebuild both notebooks, restore the original games and recompute their complete scorecard."""

from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path
import tarfile

from run import HERE, ROLES, read, prepare
from evaluate import evaluate


def restore(root, archives, local=None):
    prepare(root, local)
    (root / "evidence").mkdir()
    for packed in archives:
        with tarfile.open(packed) as archive:
            archive.extractall(root, filter="data")


def names(host, case):
    if case == "stock":
        return [host + "-stock-" + r + ".tar.gz" for r in ROLES]
    return [host + "-" + case + ".tar.gz"]


def reproduce(host, case, cache, root, local=None):
    receipts = read(HERE / "archives.json")
    require = run_path(str(HERE.parents[1] / "maze-reserves/visible-charge/last-point/kaggle/records.py"))[
        "require_asset"
    ]
    cache = cache / receipts["release"]
    cache.mkdir(parents=True, exist_ok=True)
    files = [require(cache, receipts["release"], name, receipts["files"]) for name in names(host, case)]
    restore(root, files, local)
    result = evaluate(root, case)
    if result != read(HERE / (host + ".json"))[case]:
        raise ValueError("The restored controls or camera measurements disagree with the scorecard")
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("host", choices=("mac", "ubuntu"))
    cli.add_argument("case", choices=read(HERE / "courses.json"))
    for name in ("cache", "root"):
        cli.add_argument(name, type=lambda path: Path(path).resolve())
    cli.add_argument(
        "--local", nargs=3, type=lambda path: Path(path).resolve(), metavar=("RELEASE", "TRIAL", "KIT")
    )
    a = cli.parse_args()
    if a.host == "mac" and a.case != "development":
        cli.error("The Mac played the development course")
    result = reproduce(a.host, a.case, a.cache, a.root, a.local)
    print(a.host, a.case, result["checks"])
