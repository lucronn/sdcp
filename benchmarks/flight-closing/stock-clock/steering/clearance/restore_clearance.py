"""Rebuild the trial and repeat the four-game scorecard using the public camera archives."""

from argparse import ArgumentParser
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from verify import digest, fetch


def read(path):
    return json.loads(path.read_bytes())


def verify(cache):
    cache.mkdir(parents=True, exist_ok=True)
    stock_tag = "stock-flight-balance-pictures"
    earlier_tag = "flight-visible-position-trials"
    stock_manifest = read(HERE.parents[1] / "downloads.json")
    trials_manifest = read(HERE / "downloads.json")
    earlier_manifest = read(HERE.parent / "reserves/loss-downloads.json")
    identity = read(HERE / "identity.json")
    package = "practice-source.tar.gz"
    source_archive = fetch(cache, stock_tag, package, stock_manifest[package]["sha256"])
    with TemporaryDirectory(dir=cache) as tmp:
        root = Path(tmp)
        released = root / "released/source"
        challenger = root / "clearance/source"
        with tarfile.open(source_archive) as archived:
            archived.extractall(released, filter="data")
        shutil.copytree(released, challenger)
        subprocess.run(["patch", "-p1", "-i", HERE / "agent.py.patch"], cwd=challenger, check=True)
        shutil.copyfile(HERE / "identity.json", root / "identity.json")
        for name, source in (("released", released), ("clearance", challenger)):
            assert digest(source / "agent.py") == identity[name]["agent"]
            notebook = source.parent / "contest.ipynb"
            subprocess.run([sys.executable, source / "build_submission.py", notebook], check=True)
            assert digest(notebook) == identity[name]["notebook"]
        subprocess.run(
            [sys.executable, HERE / "test_clearance.py"],
            env={**os.environ, "PYTHONPATH": str(challenger)},
            check=True,
        )
        archives = [
            (earlier_tag, "live-clearance-cameras.tar.zst", trials_manifest, None),
            (stock_tag, "full-stock-flight.tar.zst", stock_manifest, "first-stock-flight"),
            (earlier_tag, "reserve-loss-cameras.tar.zst", earlier_manifest, "fresh-released"),
        ]
        for tag, name, manifest, member in archives:
            asset = fetch(cache, tag, name, manifest[name]["sha256"])
            cmd = ["tar", "-xf", asset, "-C", root]
            if member:
                cmd.append(member)
            subprocess.run(cmd, check=True)
        for name, course, folder in (
            ("stock", "stock", "first-stock-flight"),
            ("b", "course_b", "fresh-released"),
        ):
            comparison = subprocess.check_output(
                [
                    sys.executable,
                    HERE / "replay_choices.py",
                    root,
                    root / folder,
                    "--losses",
                    HERE.parent / "before-loss/windows.json",
                    "--course",
                    course,
                ]
            )
            assert json.loads(comparison) == read(HERE / f"fixed-{name}.json")
        measured = json.loads(subprocess.check_output([sys.executable, HERE / "score.py", root]))
        assert measured == read(HERE / "results.json")
        (root / "results.json").write_text(json.dumps(measured))
        motion = json.loads(subprocess.check_output([sys.executable, HERE / "response_window.py", root]))
        assert motion == read(HERE / "response-windows.json")
        print(
            "Both notebook identities, four optical tests, two calibration recordings, four fresh scorecards and four motion windows matched."
        )
        print("Cash", measured["cash"], "advance", measured["advance"])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("cache", type=Path)
    verify(cli.parse_args().cache.resolve())
