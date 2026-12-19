"""Build an isolated two-game data directory. Leave all organizer Python and game HTML unchanged."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent


def prepare(official, target, assets):
    protocol = json.loads((HERE / "protocol.json").read_bytes())
    target.mkdir()
    (target / "assets").mkdir()
    for name in ("gga", "kaggle_evaluation"):
        shutil.copytree(
            official / name, target / name, ignore=shutil.ignore_patterns("__pycache__")
        )
    games = {}
    for key, fixture in protocol["fixtures"].items():
        name = fixture["source"] + ".html"
        if assets is None:
            with urlopen(fixture["url"], timeout=20) as source:
                data = source.read()
        else:
            data = (assets / name).read_bytes()
        assert sha256(data).hexdigest() == fixture["sha256"]
        (target / "assets" / name).write_bytes(data)
        games[key] = dict(
            title=key,
            genre="arcade",
            description=fixture["description"],
            controls=fixture["controls"],
            entry=name,
            published=False,
        )
    (target / "games.json").write_text(
        json.dumps(
            dict(
                default_minutes=protocol["minutes"],
                default_viewport=protocol["viewport"],
                games=games,
            )
        )
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("official", type=Path)
    p.add_argument("target", type=Path)
    p.add_argument("--assets", type=Path)
    args = p.parse_args()
    prepare(args.official, args.target, args.assets)
