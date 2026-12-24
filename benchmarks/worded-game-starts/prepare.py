"""Prepare unmodified upstream games and organizer Python for anonymous local practice."""

import argparse
from hashlib import file_digest, sha256
from io import BytesIO
import json
from pathlib import Path
import shutil
import tarfile
from urllib.request import urlopen
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
OFFICIAL = "4389ccac9f11cadcd38c4a4cfd1fd742e86c602c0cd0381c607087a9e32301bb"


def prepare(official, target):
    with official.open("rb") as f:
        assert file_digest(f, "sha256").hexdigest() == OFFICIAL
    target.mkdir()
    with ZipFile(official) as archive:
        for name in archive.namelist():
            if name.startswith(("gga/", "kaggle_evaluation/")):
                archive.extract(name, target)
    prepare_games(target)


def prepare_games(target, viewport=(1024, 768)):
    """Install the frozen original games in a directory containing the organizer."""
    games, provenance = {}, {}
    for key, spec in json.loads((HERE / "games.json").read_bytes()).items():
        url = f"https://codeload.github.com/{spec['upstream']}/tar.gz/{spec['revision']}"
        with urlopen(url, timeout=60) as response:
            archive_bytes = response.read()
        folder = target / "assets" / key
        files = {}
        with tarfile.open(fileobj=BytesIO(archive_bytes)) as tar:
            for member in tar:
                if not member.isfile():
                    continue
                name = Path(*Path(member.name).parts[1:])
                if not name.parts or name.is_absolute() or ".." in name.parts:
                    raise ValueError(member.name)
                destination = folder / name
                destination.parent.mkdir(parents=True, exist_ok=True)
                with tar.extractfile(member) as source, destination.open("wb") as output:
                    shutil.copyfileobj(source, output)
                files[name.as_posix()] = sha256(destination.read_bytes()).hexdigest()
        assert "index.html" in files
        provenance[key] = dict(repository=spec["upstream"], revision=spec["revision"], files=files)
        games[key] = dict(title="Practice", genre="Arcade", published=False,
                          entry=f"{key}/index.html", description=spec["description"], controls=spec["controls"])
    (target / "games.json").write_text(json.dumps(dict(default_minutes=0.5, default_viewport=list(viewport),
                                                       games=games), indent=2) + "\n")
    (target / "source.json").write_text(json.dumps(provenance, indent=2, sort_keys=True) + "\n")
    if (HERE / "source.json").is_file():
        assert json.loads((HERE / "source.json").read_bytes()) == provenance


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("official", type=Path)
    cli.add_argument("target", type=Path)
    args = cli.parse_args()
    prepare(args.official, args.target)
