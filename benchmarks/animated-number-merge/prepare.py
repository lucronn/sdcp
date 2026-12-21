"""Mount the original 2048 files next to the public organizer software."""

import argparse
import json
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile


def prepare(game, organizer_zip, output):
    fixture = json.loads(Path(__file__).with_name("fixture.json").read_bytes())
    sdk = {}
    with ZipFile(organizer_zip) as archive:
        for member in archive.infolist():
            path = Path(member.filename)
            if member.is_dir() or path.parts[0] not in {"gga", "kaggle_evaluation"}:
                continue
            if "__pycache__" in path.parts:
                continue
            if path.is_absolute() or ".." in path.parts:
                raise ValueError(path)
            sdk[path.as_posix()] = archive.read(member)
    digests = {name: sha256(raw).hexdigest() for name, raw in sdk.items()}
    digest = sha256(json.dumps(digests, sort_keys=True, separators=(",", ":")).encode())
    assert digest.hexdigest() == fixture["sdk_files_sha256"]
    assets = {}
    for name, expected in fixture["game_files"].items():
        raw = (game / name).read_bytes()
        assert sha256(raw).hexdigest() == expected, name
        assets["assets/field/" + name] = raw
    output.mkdir()
    for name, data in (assets | sdk).items():
        target = output / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    (output / "games.json").write_text(json.dumps(fixture["registry"], indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("game", "organizer_zip", "output"):
        parser.add_argument(name, type=Path)
    prepare(**vars(parser.parse_args()))
