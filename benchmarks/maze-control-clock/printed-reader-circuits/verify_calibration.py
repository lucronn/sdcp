"""Reconcile the downloaded single-game scorecards, raw clocks and rebuilt notebook."""
from pathlib import Path
import gzip
import json
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

from circuits import CANDIDATE, digest, read


def verify(evidence):
    package = read(evidence / "package.json")
    assert digest(evidence / "practice-source.tar.gz") == package["source"]
    assert package["parent"] == read(CANDIDATE / "release.json")["source"]
    assert package["notebook"] == read(CANDIDATE / "release.json")["notebook"]
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        with tarfile.open(evidence / "practice-source.tar.gz") as bundle:
            bundle.extractall(root, filter="data")
        subprocess.run([sys.executable, root / "build_submission.py", root / "rebuilt.ipynb"], cwd=root, check=True)
        assert digest(root / "rebuilt.ipynb") == package["notebook"]
        sys.path.insert(0, str(root))
        from practice_gap_clocks import missed_decision_budget
        outcomes = read(evidence / "calibration.json")
        for label in ("clean", "paused"):
            folder = evidence / label
            episode = read(folder / "practice.json")
            record, = read(folder / "gga_run_details.json")["per_game_results"]
            startup = read(folder / "notebook/listening.json")
            rows = [json.loads(s) for s in gzip.decompress((folder / "turns.jsonl.gz").read_bytes()).splitlines()]
            assert episode["notebook_sha256"] == startup["notebook_sha256"] == package["notebook"]
            assert record["seed"] == episode["seed"] == outcomes[label]["seed"]
            assert len(rows) == episode["steps"] == record["steps"] == outcomes[label]["turns"]
            assert rows[0]["image_sha256"] == outcomes[label]["opening"]
            assert all(r["preceding_gap_clock"]["gateway_clock"]["session"] == startup["profile_clock"]["session"]
                       for r in rows if "gateway_clock" in r.get("preceding_gap_clock", {}))
            assert missed_decision_budget(rows) == episode["missed_decision_budget"] == outcomes[label]["report"]
        assert all(outcomes["checks"].values())


if __name__ == "__main__":
    verify(Path(sys.argv[1]).resolve())
