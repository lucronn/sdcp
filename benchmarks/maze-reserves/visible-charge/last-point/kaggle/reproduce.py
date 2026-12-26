"""Recheck one host from published records, including the exact notebook and compressed camera."""

import argparse
from pathlib import Path
import shutil
import tarfile
from tempfile import NamedTemporaryFile
from urllib.request import Request, urlopen

from practice import HERE, verify_notebooks
from records import digest, restore_notebook
from receipt_timing import host_timings
from verify import compare, frames, ledger, maze_compare, read, roster_passed, save
from camera_stream import writer


def require_asset(directory, tag, name, pins):
    record = pins[name]
    path = directory / name
    def verify(candidate):
        if candidate.stat().st_size != record["bytes"] or digest(candidate) != record["sha256"]:
            raise ValueError(f"Downloaded file differs from the published receipt: {name}")

    if not path.exists():
        url = f"https://github.com/lucronn/sdcp/releases/download/{tag}/{name}"
        request = Request(url, headers={"User-Agent": "SDCP-practice-replay"})
        with NamedTemporaryFile(dir=directory) as transfer:
            with urlopen(request, timeout=120) as source:
                shutil.copyfileobj(source, transfer)
            transfer.flush()
            temporary = Path(transfer.name)
            verify(temporary)
            try:
                path.hardlink_to(temporary)
                return path
            except FileExistsError:
                pass
    verify(path)
    return path


def unpack(archive, output):
    with tarfile.open(archive) as tar:
        tar.extractall(output, filter="data")


def reproduce(host, assets, work):
    work.mkdir(parents=True)
    assets.mkdir(parents=True, exist_ok=True)
    release = read(HERE.parent / "candidate.json")["release"]
    hosted = read(HERE / "hosted.json")
    package = read(HERE.parent / "package.json")
    current = read(HERE / "archives.json")
    release_book = require_asset(assets, release, "sdcp-contest.ipynb", current["release"])
    returned = work / "returned.ipynb"
    restore_notebook(release_book, hosted, returned)
    verify_notebooks(release_book, returned, package, hosted)

    mac = host == "mac"
    old_stock = read(HERE.parent / ("mac-archive.json" if mac else "archives.json"))
    control = work / "control"
    unpack(require_asset(assets, release, f"{host}-stock.tar.gz", old_stock), control)
    old_maze = read(HERE.parents[1] / "mac-archives.json") if mac else old_stock
    old_tag = "maze-visible-charge" if mac else release
    archives = ("mac-checks-records.tar.gz", "mac200-decisions.zst") if mac else (
        "ubuntu-diagnostic-practice-records.tar.gz", "ubuntu-diagnostic-trial-decisions.zst")
    unpack(require_asset(assets, old_tag, archives[0], old_maze), control)
    reference = control / ("mac200" if mac else "trial")
    stream = require_asset(assets, old_tag, archives[1], old_maze)
    (reference / "decisions.zst").symlink_to(stream)

    saved = work / "saved"
    for name in current[host]["archives"]:
        unpack(require_asset(assets, release, name, current[host]["archives"]), saved)
    roster = compare(package, hosted, control / "current", saved / "stock/current")
    maze = saved / "maze"
    recorded = maze / "decisions.zst"
    # Every restored JPEG must match the saved run's own recorded length and SHA-256.
    with writer(recorded) as output:
        for _, jpeg in frames(stream, ledger(maze)):
            output.write(jpeg)
    receipt = current[host]["recorded_camera"]
    if recorded.stat().st_size != receipt["bytes"] or digest(recorded) != receipt["sha256"]:
        raise ValueError("Repacked camera differs from the first measured run")
    measured = maze_compare(reference, maze, package, hosted, work / "pictures",
                            seconds=200 if mac else 240, expected_peak=192 if mac else 408)

    if mac:
        original = read(HERE / "mac.json")
        expected_stock, expected_maze = original["roster"], original["maze"]
    else:
        expected_stock = read(HERE / "ubuntu-stock.json")["measurement"]
        expected_maze = read(HERE / "ubuntu-maze.json")["measurement"].copy()
        for key in ("recorded_stream", "reference_stream"):
            expected_maze.pop(key)
    if roster != expected_stock or measured != expected_maze:
        raise ValueError(f"Recomputed {host} results differ from the first run")
    timings = host_timings(control / "current", saved / "stock/current", reference, maze, roster)
    save(work / "receipt-timing.json", timings)
    result = dict(host=host, stock_moves=sum(r["matching_controls"] for r in roster.values()),
                  maze_moves=measured["matching_actions"], maze_pictures=measured["identical_original_jpegs"],
                  pictured_peak=measured["peak"], camera=receipt, returned_notebook=digest(returned),
                  passed=roster_passed(roster) and measured["passed"])
    save(work / "reproduced.json", result)
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("host", choices=("mac", "ubuntu"))
    cli.add_argument("assets", type=Path, help="Download cache for verified public release assets")
    cli.add_argument("work", type=Path, help="New directory for the recovered evidence")
    args = cli.parse_args()
    print(reproduce(args.host, args.assets.resolve(), args.work.resolve()))
