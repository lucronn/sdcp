"""Check the capped camera driver from the frozen archives or from the live races."""

import json
import sys
from argparse import ArgumentParser
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "sideways-before-up"))
from verify_archives import verify
from freeze import freeze, read
from portable_results import measure

if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("freeze", "measure", "restore"))
    p.add_argument("paths", nargs="+", type=Path)
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    paths = [x.resolve() for x in a.paths]
    if a.mode == "restore":
        verify(*paths, study=HERE)
    else:
        data = (freeze if a.mode == "freeze" else measure)(*paths, study=HERE)
        dest = HERE / ("frozen.json" if a.mode == "freeze" else "results.json")
        if a.check:
            assert data == read(dest)
        else:
            dest.write_text(json.dumps(data, indent=2) + "\n")
        if a.mode == "measure":
            print({k: v for k, v in data.items() if k != "roads"})
        else:
            print(
                {
                    n: [c["frame"] for c in r["original"]["changes"]]
                    for n, r in data.items()
                }
            )
