"""Verify ordinary suite logs against the measured notebooks and the published test."""

from hashlib import sha256
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent


def load(path):
    return json.loads(path.read_bytes())


def test_count(log):
    return int(re.search(r"^Ran (\d+) tests in [\d.]+s$", log, re.M)[1])


def check():
    trial = load(HERE.parent / "identity.json")
    broken = load(HERE.parents[1] / "identity.json")
    previous = load(HERE.parent / "results.json")["hosts"]
    books = dict(
        selected=trial["parent"],
        failed=broken["candidate"],
        corrected=trial["candidate"],
    )
    hashes = {
        key: sha256((HERE.parent / file).read_bytes()).hexdigest()
        for key, file in (
            ("checker", "notebook_imports.py"),
            ("test", "test_notebook_imports.py"),
        )
    }
    for host in ("mac", "linux"):
        folder = HERE / host
        results = load(folder / "suite-results.json")
        assert results["host"] == host and all(
            results[k] == v for k, v in hashes.items()
        )
        assert set(results["builds"]) == set(books)
        for label, identity in books.items():
            log = (folder / (label + ".log")).read_text()
            n = test_count(log)
            assert n == previous[host]["tests"] + 2
            missing = ["jpeg_rows.MazeBoardFilter"] if label == "failed" else []
            assert results["builds"][label] == dict(
                notebook=identity, tests=n, exit=int(bool(missing)), missing=missing
            )
            if missing:
                assert (
                    log.count("FAIL: ") == 1
                    and "FAIL: test_current_notebook_resolves_named_imports" in log
                )
                assert json.dumps(missing) in log and log.rstrip().endswith(
                    "FAILED (failures=1)"
                )
            else:
                assert log.rstrip().endswith("OK")
        editable = (folder / f"normal-{host}.txt").read_text()
        assert editable.rstrip().endswith("OK")
        print(
            f"{host}: {n} tests per rebuilt notebook, {test_count(editable)} in the editable checkout"
        )


if __name__ == "__main__":
    check()
