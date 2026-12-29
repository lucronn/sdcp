"""Keep the new run records and only the camera frames missing from revision 20."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import sys
import tarfile
from tempfile import TemporaryDirectory


BASE = "93d4cdf2b4c91b8c0764c3e2190df45d118af3535ac399b80f59ac073a6190fd"


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def cards(directory, game):
    controls = read(directory / "controls.json")
    plan = read(directory / "registration.json")
    result = read(directory / "results.json")
    assert plan["controls"] == digest(directory / "controls.json")
    assert result["registration"] == digest(directory / "registration.json")
    proof = controls["observations"][game]
    case = plan["cases"][game]
    actors = dict(result["games"][game]["players"], proof=proof)
    assert game in controls["verified"] and proof["score"] > 0
    for role, pin in dict(plan["books"], proof=case["proof_book"]).items():
        assert actors[role]["notebook"] == pin and actors[role]["seed"] == case["seed"]
    return actors


def previous(schema, source, game):
    # Validate every old JPEG and every metadata file with the original
    # recorder. Hold one game's distinct pictures while processing that game.
    path = source / "cameras" / (game + ".tar.xz")
    images = {}
    with tarfile.open(path, "r:xz") as arc:
        def get(name):
            return schema["take"](arc, name)

        for name, data in schema["members"](game, get, cards(source, game)):
            if name.endswith(".jpg"):
                key = Path(name).name
                assert images.setdefault(key, data) == data
        assert arc.next() is None
    return images


def write(archive, name, data):
    header = tarfile.TarInfo(name)
    header.size = len(data)
    archive.addfile(header, BytesIO(data))


def pack(schema, source, lab, scratch):
    stats = {}
    for game in schema["GAMES"]:
        known = previous(schema, source, game)
        file = scratch / (game + ".tar.xz")
        full = BytesIO()
        reused, added = 0, 0

        def get(name):
            return schema["regular"](lab / name).read_bytes()

        with tarfile.open(fileobj=full, mode="w:xz", preset=3) as original, tarfile.open(
                file, "x:xz", preset=3) as compact:
            for name, data in schema["members"](game, get, cards(lab, game)):
                write(original, name, data)
                if name.endswith(".jpg"):
                    key = Path(name).name
                    if key in known:
                        assert data == known[key]
                        reused += 1
                        continue
                    added += 1
                write(compact, name, data)
        stats[game] = dict(reused=reused, added=added, complete_bytes=len(full.getbuffer()),
                           archived_bytes=file.stat().st_size, sha256=digest(file))
    info = dict(previous=BASE, registration=digest(lab / "registration.json"), games=stats)
    with (scratch / "index.json").open("x") as out:
        print(json.dumps(info, indent=2), file=out)
    return info


def restore(schema, source, record, scratch):
    index = read(record / "cameras/index.json")
    assert index["previous"] == BASE
    assert index["registration"] == digest(record / "registration.json")
    for game in schema["GAMES"]:
        known = previous(schema, source, game)
        path = record / "cameras" / (game + ".tar.xz")
        expected = index["games"][game]
        assert digest(path) == expected["sha256"]
        reused, added = 0, 0
        with tarfile.open(path, "r:xz") as arc:
            def get(name):
                nonlocal reused, added
                if name.endswith(".jpg"):
                    key = Path(name).name
                    if key in known:
                        reused += 1
                        return known[key]
                    added += 1
                return schema["take"](arc, name)

            for name, data in schema["members"](game, get, cards(record, game)):
                # Paths come from the original recorder's fixed role and file lists.
                target = scratch / name
                target.parent.mkdir(parents=True, exist_ok=True)
                with target.open("xb") as out:
                    out.write(data)
            assert arc.next() is None
        assert reused == expected["reused"] and added == expected["added"]
    return index


def run(command, lab, source, record):
    assert digest(source / "registration.json") == BASE
    manifest = read(record / "registration.json")
    assert manifest["files"]["archive.py"] == digest(lab / "archive.py")
    assert manifest["files"]["circuit.py"] == digest(lab / "circuit.py")
    schema = run_path(str(lab / "archive.py"))
    assert manifest["cases"] == read(source / "registration.json")["cases"]
    if command == "pack":
        assert lab == record
        destination = record / "cameras"
    else:
        destination = lab / "pairs"
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(destination)
    with TemporaryDirectory(dir=destination.parent) as temp:
        scratch = Path(temp) / "recording"
        scratch.mkdir()
        if command == "pack":
            index = pack(schema, source, lab, scratch)
            scratch.rename(destination)
        else:
            index = restore(schema, source, record, scratch)
            (scratch / "pairs").rename(destination)
    for key in ("reused", "added", "complete_bytes", "archived_bytes"):
        print(key, sum(case[key] for case in index["games"].values()))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("command", choices=("pack", "restore"))
    for name in ("lab", "source", "record"):
        cli.add_argument(name, type=lambda p: Path(p).resolve())
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    run(**vars(cli.parse_args()))
