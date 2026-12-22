"""Download the notebooks and original ten-minute games and reproduce the published measurements."""

import json
import subprocess
import sys
import tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "maze-control-clock"))
from verify import digest, fetch, unpack


def check(root):
    root.mkdir(parents=True, exist_ok=True)
    pins = json.loads((HERE.parent / "pictured-mining/identity.json").read_bytes())
    catalog = json.loads((HERE / "archives.json").read_bytes())
    assert set(catalog) == {"previous", "revised"}
    prior = root / "previous"
    prior.mkdir(exist_ok=True)
    fetch(prior, "pictured-flight-briefs", "sdcp-contest.ipynb", pins["prior"])
    selected = fetch(
        root, "pictured-mining-controls", "sdcp-contest.ipynb", pins["trial"]
    )
    package = fetch(
        root, "pictured-mining-controls", "practice-source.tar.gz", pins["trial_source"]
    )
    source = root / "source"
    with tarfile.open(package) as archive:
        archive.extractall(source, filter="data")
    book = root / "rebuilt.ipynb"
    subprocess.run(
        [sys.executable, source / "build_submission.py", book], cwd=source, check=True
    )
    assert digest(book) == digest(selected)
    for role, entry in catalog.items():
        archive = fetch(
            root, "mining-survival-evidence", entry["name"], entry["sha256"]
        )
        assert archive.stat().st_size == entry["bytes"]
        folder = root / "games" / role
        unpack(archive, folder)
        assert len(list((folder / "pictures").glob("*.jpg"))) == entry["distinct_jpegs"]
    subprocess.run(
        [sys.executable, HERE / "survival.py", root / "games", source], check=True
    )


if __name__ == "__main__":
    check(Path(sys.argv[1]).resolve())
