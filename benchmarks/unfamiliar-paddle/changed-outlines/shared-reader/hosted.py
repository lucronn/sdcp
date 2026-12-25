"""Stage the exact selected contestant, then time both versions against its ordinary callbacks."""
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys

from compare import HERE, REPO, compare


def main(work):
    bench = REPO / "benchmarks"
    pin = json.loads((bench / "four-color-memory/visible-click-response/contest-selection/release.json").read_bytes())
    prepare = run_path(str(bench / "submission-output/public-roster/hosted-linux/prepare.py"))
    root = work / "release"
    prepare["stage"](root, notebook_release=pin, keep_source_archive=True)
    cell, = [c for c in json.loads((root / "sdcp-contest.ipynb").read_bytes())["cells"] if c["id"] == "native-helpers"]
    subprocess.run([sys.executable, "-c", "".join(cell["source"]) + "\nassert len(results) == 6 and all(results.values())"],
                   cwd=root / "source", check=True)
    from build import build
    build(root / "practice-source.tar.gz", root / "kit", work / "trial")
    compare(work / "measurements", root / "source", root / "kit")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
