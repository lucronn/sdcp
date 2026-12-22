"""Rebuild both drivers and reproduce the measurements from the published game archives."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "maze-control-clock"))
from verify import digest, fetch, unpack


def check_short_openings(games):
    for arm in ("aug-released", "aug-trial", "nov-released", "nov-trial"):
        short, full = games / arm, games / ("full-" + arm)
        sample, complete = [json.loads((folder / "pictures.json").read_bytes()) for folder in (short, full)]
        assert len(sample) == 449
        for left, right in zip(sample, complete[:len(sample)], strict=True):
            assert (left["frame"], left["recent"]) == (right["frame"], right["recent"])
        rows = [[json.loads(line) for line in (folder / "turns.jsonl").read_bytes().splitlines()]
                for folder in (short, full)]
        for left, right in zip(rows[0], rows[1][:len(sample)], strict=True):
            assert (left["frame"], left["tool"], left["params"]) == (right["frame"], right["tool"], right["params"])


def check(root):
    root.mkdir(parents=True, exist_ok=True)
    pins = json.loads((HERE / "identity.json").read_bytes())
    inventory = json.loads((HERE / "archives.json").read_bytes())
    book = fetch(root, "thrust-flight-evidence", "sdcp-contest.ipynb", pins["released"])
    package = fetch(root, "maze-display-evidence", "windowed-practice-source.tar.gz",
                    "d0c7446a5bdb028582f4ab5c1fcb4e68ef899e9580f01dadf3f9e9080d5701e3")
    with TemporaryDirectory(dir=root) as directory:
        source = Path(directory)
        with tarfile.open(package) as archive:
            archive.extractall(source, filter="data")
        released_agent = (source / "agent.py").read_bytes()
        rebuilt = source / "rebuilt.ipynb"
        for role in ("released", "trial"):
            if role == "trial":
                subprocess.run(["patch", "-p1", "-i", str(HERE / "scouting.patch")], cwd=source, check=True)
            subprocess.run([sys.executable, source / "build_submission.py", rebuilt], cwd=source, check=True)
            assert digest(rebuilt) == pins[role]
            if role == "released":
                assert rebuilt.read_bytes() == book.read_bytes()
        subprocess.run([sys.executable, HERE / "test_choice.py"], env={**os.environ, "PYTHONPATH": str(source)}, check=True)
        (source / "agent.py").write_bytes(released_agent)
        games = root / "games"
        for name, row in inventory.items():
            archive = fetch(root, row.get("tag", "mine-scouting-evidence"), row["name"], row["sha256"])
            assert archive.stat().st_size == row["bytes"]
            unpack(archive, games / name)
            assert len(list((games / name / "pictures").glob("*.jpg"))) == row["distinct_jpegs"]
        subprocess.run([sys.executable, HERE / "measure.py", games, source], check=True)
        if (HERE / "full-results.json").is_file():
            check_short_openings(games)
            subprocess.run([sys.executable, HERE / "measure.py", games, source, "--full"], check=True)
            from full_recordings import recording
            for name, receipt in json.loads((HERE / "full-recordings.json").read_bytes()).items():
                movie = fetch(root, inventory[name]["tag"], receipt["name"], receipt["sha256"])
                assert recording(games / name, movie, check_only=True) == receipt


if __name__ == "__main__":
    check(Path(sys.argv[1]).resolve())
