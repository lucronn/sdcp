"""Rebuild the three notebooks and replay the public camera and receipt archives."""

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
from pack import verify_extracted


def read(path):
    return json.loads(path.read_bytes())


def restore(cache):
    cache.mkdir(parents=True, exist_ok=True)
    ids = read(HERE / "identity.json")
    source_name = "practice-source.tar.gz"
    source = fetch(
        cache,
        "stock-flight-balance-pictures",
        source_name,
        read(HERE.parents[1] / "downloads.json")[source_name]["sha256"],
    )
    with TemporaryDirectory(dir=cache) as tmp:
        root = Path(tmp)
        shutil.copyfile(HERE / "identity.json", root / "identity.json")
        previous = None
        for name, patch in (
            ("released", None),
            ("clearance", HERE.parent / "clearance/agent.py.patch"),
            ("held", HERE / "agent.py.patch"),
        ):
            code = root / name / "source"
            if patch is None:
                with tarfile.open(source) as archive:
                    archive.extractall(code, filter="data")
            else:
                shutil.copytree(previous, code)
                subprocess.run(["patch", "-p1", "-i", patch], cwd=code, check=True)
            assert digest(code / "agent.py") == ids[name]["agent"]
            book = code.parent / "sdcp-contest.ipynb"
            subprocess.run([sys.executable, code / "build_submission.py", book], check=True)
            assert digest(book) == ids[name]["notebook"]
            previous = code
        subprocess.run(
            [sys.executable, HERE / "test_hold.py"],
            env={**os.environ, "PYTHONPATH": str(root / "held/source")},
            check=True,
        )
        old = "live-clearance-cameras.tar.zst"
        archive = fetch(
            cache,
            "flight-visible-position-trials",
            old,
            read(HERE.parent / "clearance/downloads.json")[old]["sha256"],
        )
        subprocess.run(
            ["tar", "-xf", archive, "-C", root, "fresh-c-clearance", "fresh-d-clearance"], check=True
        )
        for c in ("c", "d"):
            observed = subprocess.check_output(
                [sys.executable, HERE / "score_hold.py", root, "--fixed", root / f"fresh-{c}-clearance"]
            )
            assert json.loads(observed) == read(HERE / f"fixed-{c}.json")
        name = "held-clearance-cameras.tar.zst"
        archive = fetch(
            cache, "flight-visible-position-trials", name, read(HERE / "downloads.json")[name]["sha256"]
        )
        subprocess.run(["tar", "-xf", archive, "-C", root], check=True)
        verify_extracted(root, read(HERE / "archive-sizes.json"))
        result = json.loads(subprocess.check_output([sys.executable, HERE / "score_hold.py", root]))
        assert result == read(HERE / "results.json")
        geometry = json.loads(subprocess.check_output([sys.executable, HERE / "nearby_marks.py", root]))
        assert geometry == read(HERE / "nearby-marks.json")
        print("Three notebooks, two earlier recordings and all six new scorecards matched.")
        print("Pictured cash", result["cash"], "advance", result["advance"])


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("cache", type=Path)
    restore(p.parse_args().cache.resolve())
