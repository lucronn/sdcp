"""Bundle all four audited games with the exact participant that played them."""

import argparse
import sys
from pathlib import Path

from experiment import DATES, HERE

sys.path.insert(0, str(HERE.parent / "ten-minutes"))
from audit import read, save
from pack import digest, pack

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("runs", "package", "video", "release"):
        p.add_argument(name, type=lambda value: Path(value).resolve())
    args = p.parse_args()
    notebook = args.package / "sdcp-contest.ipynb"
    source = args.package / "practice-source.tar.gz"
    pins = read(HERE / "package.json")
    assert digest(notebook) == pins["notebook"] and digest(source) == pins["source"]
    cases = [day + "-" + role for day in DATES for role in ("parent", "trial")]
    manifest = pack(
        args.runs, HERE / "records", args.release, cases=cases, extra_assets=(notebook, source, args.video)
    )
    save(HERE / "archives.json", manifest)
