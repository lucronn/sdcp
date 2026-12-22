"""Pack the four first-attempt flights with a single copy of each original camera JPEG."""

from hashlib import sha256
import json
from zipfile import ZIP_DEFLATED, ZipFile

NAMES = ("B-released", "B-trial", "E-trial", "E-released")
RECORDS = (
    "practice.json",
    "turns.jsonl",
    "pictures.json",
    "gga_run_details.json",
    "submission.parquet",
)


def photos(packets):
    return {k for p in packets for _, k in p["recent"]} | {p["image"] for p in packets}


def pack(games, dest, names=NAMES):
    all_photos = set()
    counts = {}
    with ZipFile(dest, "x", ZIP_DEFLATED, compresslevel=4) as z:
        for name in names:
            game = games / name
            for file in RECORDS:
                z.write(game / file, name + "/" + file)
            keys = photos(json.loads((game / "pictures.json").read_bytes()))
            counts[name] = len(keys)
            for key in sorted(keys):
                file = game / "pictures" / (key + ".jpg")
                assert sha256(file.read_bytes()).hexdigest() == key
                if key not in all_photos:
                    z.write(file, "pictures/" + file.name)
                    all_photos.add(key)
    return dict(
        name=dest.name,
        sha256=sha256(dest.read_bytes()).hexdigest(),
        bytes=dest.stat().st_size,
        distinct_jpegs=len(all_photos),
        games=counts,
    )


def restore_flights(archive, output, names=NAMES):
    store = output / "pictures"
    store.mkdir(parents=True)
    with ZipFile(archive) as z:
        for name in names:
            game = output / name
            (game / "pictures").mkdir(parents=True)
            for file in RECORDS:
                (game / file).write_bytes(z.read(name + "/" + file))
            for key in photos(json.loads((game / "pictures.json").read_bytes())):
                if len(key) != 64 or any(c not in "0123456789abcdef" for c in key):
                    raise ValueError("Invalid camera digest")
                filename = key + ".jpg"
                source = store / filename
                if not source.exists():
                    data = z.read("pictures/" + filename)
                    assert sha256(data).hexdigest() == key
                    source.write_bytes(data)
                (game / "pictures" / filename).hardlink_to(source)
