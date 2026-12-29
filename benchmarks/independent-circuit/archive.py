"""Pack or restore the three graded camera recordings for each circuit game."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import re
from runpy import run_path
import tarfile
from tempfile import TemporaryDirectory


driver = run_path(str(Path(__file__).with_name("circuit.py")))
GAMES, PLAYERS = driver["GAMES"], driver["PLAYERS"]
FILES = ("practice.json", "gga_run_details.json", "submission.parquet", "turns.jsonl",
         "pictures.json", "camera-requests.jsonl")
PRIVATE = re.compile(rb"/(?:Users|home|root|var|tmp|private|srv|mnt)/|file://|Bearer\s|"
                     rb"(?:api[_-]?key|password|secret|token|authorization)[\"'\s]*[:=]", re.I)


def regular(path):
    if not path.is_file() or path.resolve(strict=True) != path:
        raise ValueError(f"Expected a regular file without symlinks: {path}")
    return path


def members(game, read, cards=None):
    """Generate only canonical names. Keep equal JPEGs adjacent for XZ compression."""
    pictures = []
    for role in ("proof", *PLAYERS):
        folder = f"pairs/{game}-{role}"
        files = {name: read(f"{folder}/{name}") for name in FILES}
        steps = driver["PROBE_SECONDS"] * 5 - 1 if role == "proof" else 149
        if cards is not None:
            hashes = {name: sha256(data).hexdigest() for name, data in files.items()}
            if cards[role]["evidence"] != hashes or cards[role]["steps"] != steps:
                raise ValueError(f"Recording differs from grade: {folder}")
        for name, data in files.items():
            if PRIVATE.search(data):
                raise ValueError(f"Private field in {folder}/{name}")
            yield f"{folder}/{name}", data
        rows = json.loads(files["pictures.json"])
        requests = files["camera-requests.jsonl"].splitlines()
        if len(rows) != steps or len(requests) != steps:
            raise ValueError(f"Incomplete recording: {folder}")
        keys = {row["image"] for row in rows}
        keys.update(key for row in rows for _, key in row["recent"])
        keys.update(key for line in requests for _, key in json.loads(line)["history"])
        for key in keys:
            if not re.fullmatch("[0-9a-f]{64}", key):
                raise ValueError(f"Invalid camera key: {folder}")
            pictures.append((key, folder))
    for key, folder in sorted(pictures):
        name = f"{folder}/pictures/{key}.jpg"
        data = read(name)
        if not data.startswith(b"\xff\xd8") or not data.endswith(b"\xff\xd9") or sha256(data).hexdigest() != key:
            raise ValueError(f"Camera JPEG mismatch: {name}")
        if PRIVATE.search(data):
            raise ValueError(f"Private field in {name}")
        yield name, data


def pack(lab, dest, games):
    controls = json.loads(regular(lab / "controls.json").read_bytes())
    results = json.loads(regular(lab / "results.json").read_bytes())
    dest.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=dest) as scratch:
        for game in games:
            proof = controls["observations"][game]
            if game not in controls["verified"] or proof["score"] < 1:
                raise ValueError(f"Unverified control: {game}")
            cards = dict(results["games"][game]["players"], proof=proof)
            case = controls["cases"][game]
            for role, pin in dict(PLAYERS, proof=case["proof_book"]).items():
                if cards[role]["notebook"] != pin or cards[role]["seed"] != case["seed"]:
                    raise ValueError(f"Wrong notebook or seed: {game}-{role}")
            path = Path(scratch) / f"{game}.tar.xz"
            with tarfile.open(path, "x:xz", preset=3) as archive:
                for name, data in members(game, lambda key: regular(lab / key).read_bytes(), cards):
                    header = tarfile.TarInfo(name)
                    header.size = len(data)
                    archive.addfile(header, BytesIO(data))
            os.link(path, dest / path.name)
            print(path.name, path.stat().st_size, sha256(path.read_bytes()).hexdigest())


def take(archive, name):
    # Read the expected regular file in sequence. Never extract archive-supplied paths.
    item = archive.next()
    if item is None or item.name != name or item.type != tarfile.REGTYPE or item.issparse():
        raise ValueError(f"Expected regular archive member: {name}")
    return archive.extractfile(item).read()


def unpack(source, out):
    games = [game for game in GAMES if (source / f"{game}.tar.xz").exists()]
    if not games:
        raise ValueError("No circuit camera archives found")
    pairs = out / "pairs"
    pairs.mkdir(parents=True, exist_ok=True)
    if pairs.is_symlink():
        raise ValueError(f"Refusing linked output directory: {pairs}")
    with TemporaryDirectory(dir=pairs) as scratch:
        for game in games:
            path = regular(source / f"{game}.tar.xz")
            with tarfile.open(path, "r:xz") as archive:
                for name, data in members(game, lambda key: take(archive, key)):
                    target = Path(scratch) / name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with target.open("xb") as file:
                        file.write(data)
                if archive.next() is not None:
                    raise ValueError(f"Unexpected extra file in {path.name}")
        folders = sorted((Path(scratch) / "pairs").iterdir())
        for folder in folders:
            if os.path.lexists(pairs / folder.name):
                raise FileExistsError(pairs / folder.name)
        for folder in folders:
            folder.rename(pairs / folder.name)
            print(folder.name)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    create = commands.add_parser("pack")
    create.add_argument("lab", type=Path)
    create.add_argument("dest", type=Path)
    create.add_argument("--games", nargs="+", choices=GAMES, default=GAMES)
    restore = commands.add_parser("unpack")
    restore.add_argument("archives", type=Path)
    restore.add_argument("out", type=Path)
    args = cli.parse_args()
    if args.command == "pack":
        pack(args.lab.resolve(), args.dest.resolve(), args.games)
    else:
        unpack(args.archives.resolve(), args.out.resolve())
