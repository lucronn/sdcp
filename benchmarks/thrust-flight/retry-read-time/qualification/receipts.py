"""Store new clocks and controls once, reusing unchanged public camera JPEGs by content."""

from hashlib import sha256
import json
import re
from zipfile import ZIP_DEFLATED, ZipFile

from package import digest

NAMES = (
    "A-candidate",
    "A-baseline",
    "C-baseline",
    "C-candidate",
    "D-candidate",
    "D-baseline",
    "B-candidate",
)
RECORDS = (
    "pictures.json",
    "turns.jsonl",
    "practice.json",
    "gga_run_details.json",
    "submission.parquet",
)


def camera_keys(folder):
    rows = json.loads((folder / "pictures.json").read_bytes())
    keys = {key for row in rows for _, key in row["recent"]} | {
        row["image"] for row in rows
    }
    assert all(re.fullmatch(r"[a-f0-9]{64}", key) for key in keys)
    return keys


def previous(historic, name):
    return (
        historic
        / ("repeat-B" if name.startswith("B-") else name[0] + "-trial")
        / "pictures"
    )


def retain(games, historic, archive):
    extra = set()
    counts = {}
    with ZipFile(archive, "x", compression=ZIP_DEFLATED) as bundle:
        for name in NAMES:
            folder = games / name
            old = previous(historic, name)
            for file in RECORDS:
                bundle.write(folder / file, name + "/" + file)
            keys = camera_keys(folder)
            counts[name] = len(keys)
            for key in sorted(keys):
                jpeg = key + ".jpg"
                source = folder / "pictures" / jpeg
                assert digest(source) == key
                if (old / jpeg).is_file():
                    assert digest(old / jpeg) == key
                elif key not in extra:
                    bundle.write(source, "pictures/" + jpeg)
                    extra.add(key)
    return {
        "name": archive.name,
        "bytes": archive.stat().st_size,
        "sha256": digest(archive),
        "distinct_pictures_per_flight": counts,
        "extra_jpegs": len(extra),
    }


def restore(archive, historic, games):
    with ZipFile(archive) as bundle:
        for name in NAMES:
            folder = games / name
            pictures = folder / "pictures"
            pictures.mkdir(parents=True)
            for file in RECORDS:
                (folder / file).write_bytes(bundle.read(name + "/" + file))
            old = previous(historic, name)
            for key in camera_keys(folder):
                jpeg = key + ".jpg"
                if (old / jpeg).is_file():
                    (pictures / jpeg).symlink_to((old / jpeg).resolve())
                else:
                    photo = bundle.read("pictures/" + jpeg)
                    assert sha256(photo).hexdigest() == key
                    (pictures / jpeg).write_bytes(photo)
