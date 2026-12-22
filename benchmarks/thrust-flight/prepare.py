"""Stage the pinned SDK and upstream game, with only the documented anonymous controls exposed."""

import argparse
import json
from hashlib import file_digest, sha256
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

PROTOCOL = json.loads(Path(__file__).with_name("protocol.json").read_bytes())


def prepare(kit, target, case):
    with kit.open("rb") as data:
        if file_digest(data, "sha256").hexdigest() != PROTOCOL["kit_sha256"]:
            raise ValueError("Unexpected organizer kit")
    with urlopen(PROTOCOL["upstream"] + "index.html", timeout=30) as response:
        html = response.read()
    if sha256(html).hexdigest() != PROTOCOL["game_sha256"]:
        raise ValueError("Unexpected upstream game")
    target.mkdir(parents=True)
    with ZipFile(kit) as original:
        for name in original.namelist():
            if name.startswith(("gga/", "kaggle_evaluation/")):
                original.extract(name, target)
    assets = target / "assets"
    assets.mkdir()
    (assets / "flight.html").write_bytes(html)
    info = {k: PROTOCOL["cases"][case][k] for k in ("description", "controls")}
    game = dict(
        title="Practice flight",
        genre="arcade",
        entry="flight.html",
        published=False,
        **info,
    )
    catalog = {
        "default_minutes": PROTOCOL["game_seconds"] / 60,
        "default_viewport": PROTOCOL["viewport"],
        "games": {"flight": game},
    }
    (target / "games.json").write_text(json.dumps(catalog, indent=2) + "\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("kit", type=Path)
    cli.add_argument("target", type=Path)
    cli.add_argument("case", choices=PROTOCOL["cases"])
    args = cli.parse_args()
    prepare(args.kit, args.target, args.case)
