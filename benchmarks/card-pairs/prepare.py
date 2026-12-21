"""Mount pinned original games beside the unchanged public competition SDK."""

import json
from hashlib import file_digest, sha256
from pathlib import Path
from zipfile import ZipFile


def prepare(organizer, sources, output, fixture=Path(__file__).with_name("fixtures.json")):
    spec = json.loads(fixture.read_bytes())
    with organizer.open("rb") as stream:
        assert file_digest(stream, "sha256").hexdigest() == spec["organizer"]
    output.mkdir()
    with ZipFile(organizer) as archive:
        for member in archive.infolist():
            path = Path(member.filename)
            if (
                member.is_dir()
                or path.parts[0] not in {"gga", "kaggle_evaluation"}
                or "__pycache__" in path.parts
            ):
                continue
            assert not path.is_absolute() and ".." not in path.parts
            target = output / path
            target.parent.mkdir(exist_ok=True, parents=True)
            target.write_bytes(archive.read(member))
    games = {}
    for i, (name, fixture) in enumerate(spec["games"].items()):
        key = f"board-{i + 1}"
        for file, identity in fixture["files"].items():
            raw = (sources / name / file).read_bytes()
            assert sha256(raw).hexdigest() == identity
            target = output / "assets" / key / file
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
        games[key] = {
            "entry": key + "/index.html",
            "title": key,
            "genre": "puzzle",
            "published": False,
            "controls": spec["controls"],
            "description": spec["description"],
        }
    registry = {
        "default_minutes": spec["minutes"],
        "default_viewport": spec["viewport"],
        "games": games,
    }
    (output / "games.json").write_text(json.dumps(registry, indent=2) + "\n")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("organizer", "sources", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--fixture", type=Path, default=Path(__file__).with_name("fixtures.json"))
    prepare(**vars(parser.parse_args()))
