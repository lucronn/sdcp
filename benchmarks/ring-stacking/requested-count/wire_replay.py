"""Exercise the Kaggle client's serialized notebook on original practice requests."""
from argparse import ArgumentParser
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
OUTPUT = HERE.parents[1] / "submission-output"
sys.path[:0] = [str(OUTPUT / "kaggle-save"), str(OUTPUT / "episode-boundaries")]
from rehearse import digest, play, read, server
from check_upload import capture
from stage import METADATA, NAME, metadata


def serialized(book, temp):
    settings = read(HERE / "package.json")
    selection = dict(release="requested-ring-count", notebook=settings["notebook"], size=book.stat().st_size)
    assert digest(book) == selection["notebook"]
    package = temp / "bundle"
    package.mkdir()
    (package / NAME).write_bytes(book.read_bytes())
    (package / METADATA).write_text(json.dumps(metadata("practice", selection)))
    payload, info = capture(package, selection, "practice")
    assert info == read(HERE / "serialization.json")
    wire = temp / "upload.ipynb"
    wire.write_bytes(payload)
    return wire, info


def replay(root, book, reader, kit):
    sys.path[:0] = [str(kit), str(reader)]
    assert digest(reader / "practice_notebook.py") == read(HERE / "controls.json")["reader"]
    results = read(HERE / "results.json")
    games = {}
    with TemporaryDirectory() as directory:
        temp = Path(directory)
        wire, info = serialized(book, temp)
        for host, pin in read(HERE / "archives.json")["games"].items():
            path = root / pin["name"]
            assert digest(path) == pin["sha256"]
            with ZipFile(path) as files:
                for case in ("five", "six"):
                    name = "trial-" + case
                    card = results[host][name]
                    with TemporaryDirectory(dir=temp) as scratch:
                        folder = Path(scratch)
                        archive = Path(files.extract(name + ".tar.gz", folder))
                        assert digest(archive) == card["archive_sha256"]
                        with tarfile.open(archive) as recording:
                            recording.extractall(folder, filter="data")
                        target = folder / "game"
                        assert read(target / "practice.json")["notebook_sha256"] == digest(book)
                        with server(reader, kit, wire, folder / "server") as (client, _):
                            actions, check = play(client, (target, card["decisions"]), StringIO())
                        assert check["matches_live"] == check["turns"] == card["decisions"]
                        requests = sha256()
                        for request, _ in actions:
                            requests.update(bytes.fromhex(request))
                        assert requests.hexdigest() == card["request_digest"]
                        encoded = json.dumps(actions, sort_keys=True, separators=(",", ":")).encode()
                        games[host + "-" + case] = dict(
                            verified=check["matches_live"], request_and_action_sha256=sha256(encoded).hexdigest(),
                        )
                        print(host, case, check["matches_live"], file=sys.stderr, flush=True)
    return dict(upload=info["upload_sha256"], games=games,
                matched=sum(x["verified"] for x in games.values()))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("root", "book", "reader", "kit"):
        cli.add_argument(field, type=lambda value: Path(value).resolve())
    print(json.dumps(replay(**vars(cli.parse_args())), indent=2))
