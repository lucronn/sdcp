"""Rebuild the distributed notebook and check its six Ubuntu pairs and short-stock originals."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
from outcomes import report
from relay import compare


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def verify(download):
    manifest = read(HERE / "selected-assets.json")
    for name, meta in manifest.items():
        file = download / name
        assert file.stat().st_size == meta["bytes"] and digest(file) == meta["sha256"], name
    identities = read(HERE / "builds.json")
    assert digest(download / "sdcp-contest.ipynb") == identities["trial"]["notebook"]
    expected = read(HERE / "qualification-results.json")
    assert set(expected["games"]) == set("abcdef")
    with TemporaryDirectory() as folder:
        work = Path(folder)
        subprocess.run(["tar", "-xf", download / "six-board-games.tar.zst", "-C", work], check=True)
        parent = work / "baseline-source.tar.gz"
        assert digest(parent) == read(HERE / "practice.json")["source"]
        for file, rel, role in ((parent, "baseline", "release"), (download / "practice-source.tar.gz", "candidate", "trial")):
            source = work / rel
            with tarfile.open(file) as archive:
                archive.extractall(source, filter="data")
            rebuilt = work / (role + ".ipynb")
            subprocess.run([sys.executable, "build_submission.py", rebuilt], cwd=source, check=True)
            assert digest(rebuilt) == identities[role]["notebook"]
        scores = report(HERE, work / "cameras", work / "baseline", work / "candidate", "abcdef")
        assert scores["all_reported_game_checks_passed"]
        for case, board in scores["boards"].items():
            measured = expected["games"][case]
            assert board == measured["board"] and measured["passed"]
            trial = board["players"]["trial"]
            assert trial["decisions"] == 299 and trial["frames"] == 1200 and trial["clean"]
            assert trial["all_clicks_acknowledged"] and not trial["missing_scheduled_frames"]
            folder = work / "cameras" / case
            assert compare(folder)["matched_groups"] == measured["matched_relay"]
            if case in ("c", "f"):
                record = read(folder / "replay.json")
                assert record == measured["clock"]
                if case == "c":
                    assert record["cpu_reduction_pct"] >= 25
        stock = work / "stock"
        stock.mkdir()
        subprocess.run(["tar", "-xf", download / "stock-and-saves.tar.zst", "-C", stock], check=True)
        config = work / "config"
        subprocess.run([sys.executable, HERE.parent / "repeat-opening/direct_stock.py", config, "--candidate-study", HERE], check=True)
        result = json.loads(subprocess.check_output(
            [sys.executable, HERE.parents[3] / "three-in-a-row/check_compatibility.py", stock, "--study", config,
             "--source-tests", "605", "618"]
        ))
        assert result == read(stock / "comparison.json") == expected["stock"]["result"]
        assert result["passed"] and set(result["save_layouts"]) == {"flat", "nested"}
        assert len(result["stock"]) == 4
        for key in ("matching_pictures", "matching_controls"):
            assert sum(row[key] for row in result["stock"].values()) == 596
    print("Rebuilt both notebook identities and verified the twelve Ubuntu games, both saves and 596 stock turns.")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("downloads", type=Path)
    verify(cli.parse_args().downloads.resolve())
