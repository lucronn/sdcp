"""Restore a single practice game and keep only new camera bytes."""
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import re
import tarfile
from tempfile import TemporaryDirectory


def recorded(schema, source, game, cards, root):
    """Use the registered four-camera reader. Equal images share one scratch inode."""
    known = {}
    archive = source / "cameras" / (game + ".tar.xz")
    with tarfile.open(archive, "r:xz") as saved:
        def get(name):
            return schema["take"](saved, name)

        for name, data in schema["members"](game, get, cards):
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.suffix == ".jpg" and target.name in known:
                os.link(known[target.name], target)
            else:
                with target.open("xb") as f:
                    f.write(data)
                if target.suffix == ".jpg":
                    known[target.name] = target
        if saved.next() is not None:
            raise ValueError(f"Unexpected member in {archive}")
    return known


def picture_names(files):
    pictures = json.loads(files["pictures.json"])
    requests = files["camera-requests.jsonl"].splitlines()
    assert len(pictures) == len(requests) == 149
    keys = {row["image"] for row in pictures}
    keys.update(key for row in pictures for _, key in row["recent"])
    keys.update(key for line in requests for _, key in json.loads(line)["history"])
    for key in sorted(keys):
        if not re.fullmatch("[0-9a-f]{64}", key):
            raise ValueError("Invalid picture reference")
        yield key + ".jpg"


def check_jpeg(name, data):
    if (not data.startswith(b"\xff\xd8") or not data.endswith(b"\xff\xd9")
            or name != sha256(data).hexdigest() + ".jpg"):
        raise ValueError(f"Invalid original picture {name}")


def restore(schema, path, known, folder):
    """Read in canonical order. Archive-supplied paths never select the destination."""
    pictures = folder / "pictures"
    pictures.mkdir(parents=True)
    with tarfile.open(path, "r:xz") as saved:
        files = {name: schema["take"](saved, name) for name in schema["FILES"]}
        for name, data in files.items():
            (folder / name).write_bytes(data)
        for name in picture_names(files):
            if name in known:
                check_jpeg(name, known[name].read_bytes())
                os.link(known[name], pictures / name)
            else:
                data = schema["take"](saved, "pictures/" + name)
                check_jpeg(name, data)
                (pictures / name).write_bytes(data)
        if saved.next() is not None:
            raise ValueError(f"Unexpected extra member in {path}")


def pack(schema, write, folder, known, destination):
    """Measure both XZ encodings. Add the new archive only after an exact restore."""
    files = {name: schema["regular"](folder / name).read_bytes() for name in schema["FILES"]}
    material = list(picture_names(files))
    complete = BytesIO()
    extra = BytesIO()
    reused = 0
    with tarfile.open(fileobj=complete, mode="w:xz", preset=3) as full, tarfile.open(
            fileobj=extra, mode="w:xz", preset=3) as patch:
        for name, data in files.items():
            if schema["PRIVATE"].search(data):
                raise ValueError(f"Private field in {name}")
            write(full, name, data)
            write(patch, name, data)
        for name in material:
            member = "pictures/" + name
            data = schema["regular"](folder / member).read_bytes()
            check_jpeg(name, data)
            write(full, member, data)
            if name in known:
                assert known[name].read_bytes() == data
                reused += 1
            else:
                if schema["PRIVATE"].search(data):
                    raise ValueError(f"Private field in {name}")
                write(patch, member, data)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as temp:
        path = Path(temp) / destination.name
        path.write_bytes(extra.getvalue())
        check = Path(temp) / "check"
        restore(schema, path, known, check)
        assert all((check / name).read_bytes() == data for name, data in files.items())
        assert sorted(p.name for p in (check / "pictures").iterdir()) == material
        for name in material:
            assert (folder / "pictures" / name).read_bytes() == (check / "pictures" / name).read_bytes()
        os.link(path, destination)
    return dict(sha256=sha256(extra.getbuffer()).hexdigest(), archive_bytes=len(extra.getbuffer()),
                standalone_bytes=len(complete.getbuffer()), reused=reused, added=len(material) - reused,
                metadata_files=len(files))
