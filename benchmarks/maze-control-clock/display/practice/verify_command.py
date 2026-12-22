"""Verify the public practice source, its notebook build and both regular x86-64 command receipts."""

import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from runner import CONFIG, HERE, digest, package, score

sys.path.insert(0, str(HERE.parents[1]))
from verify import fetch


def verify_command(root):
    root.mkdir(parents=True, exist_ok=True)
    receipt = json.loads((HERE / "package.json").read_bytes())
    old = fetch(root, CONFIG["release"], "practice-source.tar.gz", CONFIG["source"])
    updated = fetch(root, "maze-display-evidence", receipt["name"], receipt["sha256"])
    with TemporaryDirectory(dir=root) as directory:
        tmp = Path(directory)
        fresh = tmp / "rebuilt.tar.gz"
        source = tmp / "source"
        package(old, fresh, source)
        assert digest(fresh) == digest(updated)
        assert digest(source / "practice_notebook.py") == receipt["runner_sha256"]
        assert digest(source / "sdcp-contest.ipynb") == receipt["notebook_sha256"]
    evidence = HERE / "records"
    observed = score(evidence)
    assert (
        observed == json.loads((evidence / "results.json").read_bytes())
        and observed["passes"]
    )
    print(
        "Rebuilt the downloadable practice source and verified both regular maze commands."
    )


if __name__ == "__main__":
    verify_command(Path(sys.argv[1]).resolve())
