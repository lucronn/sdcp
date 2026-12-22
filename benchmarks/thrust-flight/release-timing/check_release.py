"""Rebuild the timing trial and verify the six original camera feeds from their public downloads."""

import json
import subprocess
import sys
import tarfile
from pathlib import Path
from tempfile import TemporaryDirectory

from measure import CONFIG, HERE, compare

sys.path.insert(0, str(HERE.parents[1] / "maze-control-clock"))
from verify import digest, fetch, unpack


def verify(root):
    root.mkdir(parents=True, exist_ok=True)
    parent_tag = "thrust-flight-evidence"
    package = fetch(root, parent_tag, "practice-source.tar.gz", CONFIG["source"])
    with TemporaryDirectory(dir=root) as work:
        work = Path(work)
        source = work / "source"
        with tarfile.open(package) as archive:
            archive.extractall(source, filter="data")
        book = source / "sdcp-contest.ipynb"
        for role in ("parent", "trial"):
            if role == "trial":
                subprocess.run(
                    ["patch", "-p1", "-i", HERE / "early-release.patch"],
                    cwd=source,
                    check=True,
                )
            subprocess.run(
                [sys.executable, "build_submission.py", book], cwd=source, check=True
            )
            assert digest(book) == CONFIG[role]
        for metadata, tag, target in (
            (HERE.parent / "archive.json", parent_tag, work / "released"),
            (HERE / "archive.json", "thrust-release-timing", work / "earlier"),
        ):
            receipt = json.loads(metadata.read_bytes())
            archive = fetch(root, tag, receipt["name"], receipt["sha256"])
            assert archive.stat().st_size == receipt["bytes"]
            unpack(archive, target)
        outcome = compare(work / "released", work / "earlier")
        assert json.loads(json.dumps(outcome)) == json.loads(
            (HERE / "results.json").read_bytes()
        )
        print(
            "Verified both notebook builds, six camera feeds, all replies and the three course comparisons."
        )


if __name__ == "__main__":
    verify(Path(sys.argv[1]).resolve())
