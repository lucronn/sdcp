"""Preserve every SDK record and store a given camera picture just once."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
from runpy import run_path
import sys
import tarfile
from tempfile import TemporaryDirectory


PREVIOUS = "719409d21d88e27ad193f899d1af35300068ca7d8f13946a4a1e274b2b069cb9"


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def previous(study, schema, game):
    earlier = study / "pairing/rematch"
    before = study / "rematches/rematch"
    helper = run_path(str(study / "rematches/cameras.py"))
    index = read(before / "cameras/index.json")
    assert PREVIOUS == index["registration"] == digest(before / "registration.json")
    assert index["previous"] == helper["BASE"] == digest(earlier / "registration.json")
    known = helper["previous"](schema, earlier, game)
    path = before / "cameras" / (game + ".tar.xz")
    assert digest(path) == index["games"][game]["sha256"]
    with tarfile.open(path, "r:xz") as archive:
        def get(name):
            if name.endswith(".jpg") and Path(name).name in known:
                return known[Path(name).name]
            return schema["take"](archive, name)

        extra = {}
        for name, data in schema["members"](game, get, helper["cards"](before, game)):
            if name.endswith(".jpg"):
                assert extra.setdefault(Path(name).name, data) == data
        assert archive.next() is None
    return known | extra


def extended(schema, get, cards):
    for role in ("reference", "trial"):
        start = "full/pairs/discs-" + role
        files = {name: get(start + "/" + name) for name in schema["FILES"]}
        hashes = {name: sha256(raw).hexdigest() for name, raw in files.items()}
        assert hashes == cards[role]["evidence"] and cards[role]["steps"] == 224
        for name, data in files.items():
            assert not schema["PRIVATE"].search(data)
            yield start + "/" + name, data
        rows = json.loads(files["pictures.json"])
        requests = files["camera-requests.jsonl"].splitlines()
        assert len(rows) == len(requests) == 224
        keys = {item["image"] for item in rows}
        keys.update(key for item in rows for _, key in item["recent"])
        keys.update(key for line in requests for _, key in json.loads(line)["history"])
        for key in sorted(keys):
            assert re.fullmatch("[0-9a-f]{64}", key)
            name = start + "/pictures/" + key + ".jpg"
            jpeg = get(name)
            assert sha256(jpeg).hexdigest() == key and jpeg.startswith(b"\xff\xd8") and jpeg.endswith(b"\xff\xd9")
            assert not schema["PRIVATE"].search(jpeg)
            yield name, jpeg


def members(study, schema, record, game, get):
    cards = run_path(str(study / "rematches/cameras.py"))["cards"](record / "rematch", game)
    for name, data in schema["members"](game, lambda path: get("rematch/" + path), cards):
        yield "rematch/" + name, data
    if game == "discs":
        yield from extended(schema, get, read(record / "full/results.json")["players"])


def pack(study, schema, record, scratch):
    write = run_path(str(study / "rematches/cameras.py"))["write"]
    games = {}

    def get(name):
        return schema["regular"](record / name).read_bytes()

    for game in schema["GAMES"]:
        known = previous(study, schema, game)
        path = scratch / (game + ".tar.xz")
        complete = BytesIO()
        reused = added = 0
        with tarfile.open(fileobj=complete, mode="w:xz", preset=3) as full, tarfile.open(
                path, "x:xz", preset=3) as archive:
            for name, data in members(study, schema, record, game, get):
                write(full, name, data)
                if name.endswith(".jpg"):
                    key = Path(name).name
                    if key in known:
                        assert known[key] == data
                        reused += 1
                        continue
                    known[key] = data
                    added += 1
                write(archive, name, data)
        games[game] = dict(reused=reused, added=added, complete_bytes=len(complete.getbuffer()),
                           archived_bytes=path.stat().st_size, sha256=digest(path))
    index = dict(previous=PREVIOUS, registration=digest(record / "rematch/registration.json"),
                 extended=digest(record / "full/results.json"), games=games)
    with (scratch / "index.json").open("x") as out:
        print(json.dumps(index, indent=2), file=out)
    return index


def restore(study, schema, record, scratch, games=None):
    index = read(record / "cameras/index.json")
    assert index["previous"] == PREVIOUS
    assert index["registration"] == digest(record / "rematch/registration.json")
    assert index["extended"] == digest(record / "full/results.json")
    for game in games or schema["GAMES"]:
        known = previous(study, schema, game)
        path = record / "cameras" / (game + ".tar.xz")
        expected = index["games"][game]
        assert digest(path) == expected["sha256"]
        reused = added = 0
        with tarfile.open(path, "r:xz") as archive:
            def get(name):
                nonlocal reused, added
                if name.endswith(".jpg"):
                    key = Path(name).name
                    if key in known:
                        reused += 1
                        return known[key]
                    added += 1
                    known[key] = schema["take"](archive, name)
                    return known[key]
                return schema["take"](archive, name)

            # Use canonical names from the camera manifests, never archive-supplied paths.
            for name, data in members(study, schema, record, game, get):
                dest = scratch / name
                dest.parent.mkdir(exist_ok=True, parents=True)
                with dest.open("xb") as out:
                    out.write(data)
            assert archive.next() is None
        assert (reused, added) == (expected["reused"], expected["added"])
    return index


def run(command, benchmarks, record, workspace):
    study = benchmarks / "round-entry"
    lab = workspace / "rematch"
    plan = read(record / "rematch/registration.json")
    for filename in ("archive.py", "circuit.py"):
        assert digest(lab / filename) == plan["files"][filename]
    schema = run_path(str(lab / "archive.py"))
    assert plan["cases"] == read(study / "rematches/rematch/registration.json")["cases"]
    with TemporaryDirectory(dir=workspace) as temp:
        scratch = Path(temp) / "recording"
        scratch.mkdir()
        if command == "pack":
            assert workspace == record and not (record / "cameras").exists()
            index = pack(study, schema, record, scratch)
            scratch.rename(record / "cameras")
        else:
            paths = [Path(name) / "pairs" for name in ("rematch", "full")]
            for path in paths:
                target = workspace / path
                assert not target.exists() and not target.is_symlink() and not target.parent.is_symlink()
            index = restore(study, schema, record, scratch)
            for path in paths:
                (workspace / path).parent.mkdir(exist_ok=True)
                (scratch / path).rename(workspace / path)
    for key in ("reused", "added", "complete_bytes", "archived_bytes"):
        print(key, sum(game[key] for game in index["games"].values()))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("command", choices=("pack", "restore"))
    for field in ("benchmarks", "record", "workspace"):
        cli.add_argument(field, type=lambda path: Path(path).resolve())
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    run(**vars(cli.parse_args()))
