"""Identify the organizer, asset set and active sources used by this host."""

import json
import sys
from hashlib import file_digest
from pathlib import Path


def digest(path):
    with path.open("rb") as source:
        return file_digest(source, "sha256").hexdigest()


def capture(project, official):
    files = (
        "games.json",
        "assets.sha256",
        "gga/browser.py",
        "gga/game.py",
        "gga/lockstep.py",
        "kaggle_evaluation/gga_gateway.py",
        "dataset_provenance.json",
    )
    checked = set()
    root = (official / "assets").resolve()
    for line in (official / "assets.sha256").read_text().splitlines():
        if not line.strip():
            continue
        expected, name = line.split(None, 1)
        asset = (root / name).resolve()
        assert (
            asset.is_relative_to(root)
            and name not in checked
            and digest(asset) == expected
        )
        checked.add(name)
    assert checked
    return {
        "organizer": {name: digest(official / name) for name in files},
        "verified_assets": len(checked),
        "active_notebook": digest(project / "runs/verified-notebooks/current.ipynb"),
        "installed_practice": digest(project / "practice_notebook.py"),
    }


if __name__ == "__main__":
    print(json.dumps(capture(*(Path(x).resolve() for x in sys.argv[1:])), indent=2))
