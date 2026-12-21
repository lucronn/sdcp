"""Verify the notebook choice from these fresh results and any required stock comparison."""

from hashlib import sha256
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

from review_pictures import CARDS, HERE
from audit import read


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def verify():
    frozen = read(HERE / "frozen.json")
    result = read(HERE / "results.json")
    selection = read(HERE / "selection.json")
    assert selection["previous"] == frozen["parent"]
    eligible = result["qualifies_for_stock_regression"]
    if eligible:
        sys.path.insert(0, str(CARDS.parent / "crate-pushing/goal-check"))
        from roster import read_circuit, compare_circuits

        release = (
            CARDS.parent
            / "worded-game-starts/block-court/horizontal-steps/qualification/stock/preview-timed"
        )
        reports = compare_circuits(
            read_circuit(release, frozen["parent"]),
            read_circuit(HERE / "stock", frozen["trial"]),
        )
        assert reports == read(HERE / "stock.json")
        eligible = all(row["qualifies"] for row in reports.values())
    assert selection["promoted"] is eligible
    assert selection["selected"] == frozen["trial" if eligible else "parent"]
    if eligible:
        archive = HERE / "practice-source.tar.gz"
        assert selection["source_sha256"] == digest(archive)
        assert selection["cards_sha256"] == digest(HERE / "results.json")
        assert selection["stock_sha256"] == digest(HERE / "stock.json")
        assert selection["full_suite_sha256"] == digest(HERE / "installed-suite.txt")
        for name in ("packaged-suite.txt", "installed-suite.txt"):
            log = (HERE / name).read_text()
            assert "Ran 506 tests" in log and log.endswith("OK\n")
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            with tarfile.open(archive) as packed:
                packed.extractall(root, filter="data")
            book = root / "sdcp-contest.ipynb"
            subprocess.run(
                [sys.executable, "build_submission.py", str(book)], cwd=root, check=True
            )
            assert digest(book) == selection["selected"]
    print("Selected notebook", selection["selected"])


if __name__ == "__main__":
    verify()
