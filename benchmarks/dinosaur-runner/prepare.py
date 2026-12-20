"""Build an anonymous local practice kit from the pinned browser game and organizer SDK."""

import argparse
import json
import shutil
from hashlib import sha256
from pathlib import Path


def prepare(upstream, sdk, dest):
    fixture = json.loads(Path(__file__).with_name("protocol.json").read_bytes())
    dest.mkdir()
    for name in ("gga", "kaggle_evaluation"):
        shutil.copytree(
            sdk / name,
            dest / name,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
        )
    game = dest / "assets" / "field"
    for name, expected in fixture["files"].items():
        raw = (upstream / name).read_bytes()
        assert sha256(raw).hexdigest() == expected, name
        path = game / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
    (dest / "games.json").write_text(
        json.dumps(
            {
                "default_minutes": 0.5,
                "default_viewport": [800, 600],
                "games": {
                    "field-a": {
                        "title": "field-a",
                        "genre": "arcade",
                        "entry": "field/index.html",
                        "published": False,
                        "description": fixture["description"],
                        "controls": fixture["controls"],
                    }
                },
            },
            indent=2,
        )
        + "\n"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("upstream", "sdk", "dest"):
        parser.add_argument(key, type=Path)
    prepare(**vars(parser.parse_args()))
