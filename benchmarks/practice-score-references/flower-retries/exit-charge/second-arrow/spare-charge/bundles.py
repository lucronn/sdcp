"""Share byte-identical evidence files with the previous public game, preserving each new gateway receipt."""

from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3]))
from pack import pack


def save(run, output, base=None):
    if base is None:
        pack(run, output, False, False)
        return
    with TemporaryDirectory() as tmp:
        whole = Path(tmp) / "game.tar.xz"
        pack(run, whole, False, False)
        with (
            tarfile.open(base, "r:xz") as old,
            tarfile.open(whole, "r|xz") as fresh,
            tarfile.open(output, "w:xz", preset=1) as dest,
        ):
            previous = {
                f.name: sha256(old.extractfile(f).read()).hexdigest()
                for f in old
                if f.isfile()
            }
            shared = {}
            for member in fresh:
                if not member.isfile():
                    continue
                data = fresh.extractfile(member).read()
                digest = sha256(data).hexdigest()
                if previous.get(member.name) == digest:
                    shared[member.name] = digest
                else:
                    dest.addfile(member, BytesIO(data))
            body = json.dumps(shared, sort_keys=True).encode()
            manifest = tarfile.TarInfo("shared-files.json")
            manifest.size = len(body)
            dest.addfile(manifest, BytesIO(body))
    print(output.name, len(shared), "shared files;", output.stat().st_size, "bytes")


def restore(archive, root, base=None):
    with tarfile.open(archive) as bundle:
        bundle.extractall(root, filter="data")
    index = root / "shared-files.json"
    if base is None:
        assert not index.exists()
        return
    shared = json.loads(index.read_bytes())
    with tarfile.open(base, "r|xz") as original:
        for member in original:
            if member.name not in shared:
                continue
            assert (
                member.isfile()
                and not Path(member.name).is_absolute()
                and ".." not in Path(member.name).parts
            )
            data = original.extractfile(member).read()
            assert sha256(data).hexdigest() == shared.pop(member.name)
            path = root / member.name
            assert not path.exists()
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
    assert not shared
    index.unlink()
