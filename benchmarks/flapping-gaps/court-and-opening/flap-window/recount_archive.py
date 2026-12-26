"""Extract the released camera bundle and reconstruct both measurements from its bytes."""
import json
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory

from intervention import audit as intervene
from verify import audit


def check(archive, kit):
    here = Path(__file__).resolve().parent
    scores = json.loads((here / "results.json").read_bytes())
    diagnostic = json.loads((here / "intervention.json").read_bytes())
    with TemporaryDirectory() as destination, tarfile.open(archive) as bundle:
        records = Path(destination)
        bundle.extractall(records, filter="data")
        if audit(records, kit) != scores:
            raise ValueError("Published courses differ from the archived cameras")
        if intervene(records, kit, diagnostic["notebook"]["one-action"]) != diagnostic:
            raise ValueError("Single-action result differs from the archived cameras")
    print(f"{len(scores['courses'])} course pairs and the single-action intervention reproduced")


if __name__ == "__main__":
    check(*map(Path, sys.argv[1:]))
