"""Prepare two anonymous viewports with the same pinned game and ordinary gateway."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent


def prepare(official, destination, source, alternate=False, fresh=False):
    protocol = json.loads((HERE / "protocol.json").read_bytes())
    if source is None:
        with urlopen(protocol["asset_url"], timeout=20) as response:
            game = response.read()
    else:
        game = source.read_bytes()
    assert sha256(game).hexdigest() == protocol["asset_sha256"]
    destination.mkdir()
    (destination / "assets").mkdir()
    (destination / "assets/field.html").write_bytes(game)
    for module in ("gga", "kaggle_evaluation"):
        shutil.copytree(
            official / module,
            destination / module,
            ignore=shutil.ignore_patterns("__pycache__"),
        )
    games = {
        name: dict(
            title="Field",
            genre="arcade",
            viewport=size,
            entry="field.html",
            published=False,
            controls=protocol["alternate_controls" if alternate else "controls"],
            description=protocol["description"],
        )
        for name, size in protocol["fresh_viewports" if fresh else "viewports"].items()
    }
    (destination / "games.json").write_text(
        json.dumps(dict(default_minutes=1, default_viewport=[800, 600], games=games))
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("official", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--alternate-controls", action="store_true")
    parser.add_argument("--fresh", action="store_true")
    args = parser.parse_args()
    prepare(
        args.official,
        args.destination,
        args.source,
        args.alternate_controls,
        args.fresh,
    )
