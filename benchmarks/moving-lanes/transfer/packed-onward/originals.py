"""Replay the two full July cameras, May win and unseen August using the rebuilt sources."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
REPLAY = HERE.parent / "multiple-frogs/replay.py"
CASES = {"full-onward-earlier-july": ("release", "72eac4105f32ad1e373b006dbab2b52117107f7f7a135a541f4350402c7dbcaa"),
         "full-onward-trial-july": ("trial", "2e50e591a98ef489e55d8edbcf83d1b8e5308074ab853f3b676dc74421a3b251"),
         "onward-trial-may": ("trial", "2e50e591a98ef489e55d8edbcf83d1b8e5308074ab853f3b676dc74421a3b251"),
         "onward-trial-august": ("trial", "2e50e591a98ef489e55d8edbcf83d1b8e5308074ab853f3b676dc74421a3b251")}


def check(release, trial, kit, originals):
    ids = json.loads((HERE / "builds.json").read_bytes())
    sources = {"release": release, "trial": trial}
    reports = {}
    with TemporaryDirectory() as tmp:
        for role, source in sources.items():
            book = Path(tmp) / (role + ".ipynb")
            subprocess.run([sys.executable, "build_submission.py", book], cwd=source, check=True)
            assert sha256(book.read_bytes()).hexdigest() == ids[role]["notebook"]
    for name, (role, recorded_book) in CASES.items():
        run = originals / name
        assert json.loads((run / "practice.json").read_bytes())["notebook_sha256"] == recorded_book
        result = json.loads(subprocess.check_output([sys.executable, REPLAY, sources[role], kit, run]))
        assert result["matching"] == result["turns"] and result["first_difference"] is None, (name, result)
        reports[name] = {"served": recorded_book, "replayed": ids[role]["notebook"],
                         "camera_sha256": sha256((run / "pictures.json").read_bytes()).hexdigest(),
                         "controls": result}
        print(name, result["turns"], file=sys.stderr, flush=True)
    return reports


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("release", "trial", "kit", "originals"):
        cli.add_argument(name, type=lambda s: Path(s).resolve())
    args = cli.parse_args()
    print(json.dumps(check(**vars(args)), indent=2))
