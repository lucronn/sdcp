"""Verify the notebook choice from the stock games, the installed repeat and the exact package."""

import json
import subprocess
import sys
import tarfile
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from results import compare
from score import HERE, Observer, load, outcome

BENCH = HERE.parents[1]


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def main():
    selection = load(HERE / "selection.json")
    trial = load(HERE / "frozen.json")["trial"]
    previous = load(HERE.parent / "frozen.json")["release"]
    assert selection["previous"] == previous
    assert compare() == load(HERE / "results.json")
    assert load(HERE / "results.json")["qualified_for_release_checks"]
    sys.path.insert(0, str(BENCH / "crate-pushing/goal-check"))
    from roster import compare_circuits, read_circuit

    stock = compare_circuits(
        read_circuit(BENCH / "card-pairs/print-motion/stock", previous),
        read_circuit(HERE / "stock", trial),
    )
    assert stock == load(HERE / "stock.json")
    stock_ok = all(row["qualifies"] for row in stock.values())
    if not stock_ok:
        assert not selection["promoted"] and selection["selected"] == previous
        return
    repeat = outcome(HERE / "repeat-d", Observer(HERE))
    assert repeat == load(HERE / "repeat-d/score.json")

    def turns(folder):
        with tarfile.open(HERE / folder / "game.tar.gz") as a:
            return [json.loads(s) for s in a.extractfile("turns.jsonl")]

    pairs = list(zip(turns("trial-d"), turns("repeat-d"), strict=True))
    actions = sum(
        all(a[k] == b[k] for k in ("frame", "tool", "params")) for a, b in pairs
    )
    photos = sum(a["image_sha256"] == b["image_sha256"] for a, b in pairs)
    report = load(HERE / "installed-repeat.json")
    assert (actions, photos) == (report["controls_matched"], report["pictures_matched"])
    assert (
        report["won"] == repeat["verified_win"]
        and report["open"] == repeat["final_open"]
    )
    ready = (
        repeat["clean"]
        and repeat["verified_win"]
        and repeat["response_for_every_click"]
        and repeat["unproved_after_opening"] == 0
        and actions == 299
    )
    assert selection["promoted"] == ready
    if ready:
        assert selection["selected"] == trial and selection["source_sha256"] == digest(
            HERE / "practice-source.tar.gz"
        )
        assert selection["stock_sha256"] == digest(HERE / "stock.json")
        assert selection["repeat_sha256"] == digest(HERE / "installed-repeat.json")
        assert selection["full_suite_sha256"] == digest(HERE / "installed-suite.txt")
        for name in ("packaged-suite.txt", "installed-suite.txt"):
            s = (HERE / name).read_text()
            assert "Ran 515 tests" in s and s.endswith("OK\n")
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            book = root / "rebuilt.ipynb"
            with tarfile.open(HERE / "practice-source.tar.gz") as archive:
                archive.extractall(root, filter="data")
            subprocess.run(
                [sys.executable, "build_submission.py", book], cwd=root, check=True
            )
            assert digest(book) == trial
    print("Selection, stock games, source and installed-game comparison verified.")


if __name__ == "__main__":
    main()
