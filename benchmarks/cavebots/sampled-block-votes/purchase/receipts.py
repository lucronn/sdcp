"""Store the new request ledgers with references to the original game pictures."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from live import compare


def pack(root, output):
    names = ("camera-requests.jsonl","pictures.json","turns.jsonl","practice.json",
             "submission.parquet","gga_run_details.json","notebook/listening.json")
    with tarfile.open(output, "x:gz") as archive:
        for role in ("live-parent","live-trial"):
            for name in names:
                data = (root/role/name).read_bytes()
                member = tarfile.TarInfo(f"{role}/{name}")
                member.size = len(data)
                archive.addfile(member, BytesIO(data))


def restore(ledgers, previous_cameras, kit):
    with TemporaryDirectory(dir=ledgers.parent) as temp:
        root = Path(temp)
        with tarfile.open(ledgers) as archive:
            archive.extractall(root,filter="data")
        pool = root/"pictures"
        pool.mkdir()
        with tarfile.open(previous_cameras,"r|gz") as archive:
            for entry in archive:
                path = Path(entry.name)
                if entry.isfile() and path.parent.name == "pictures" and path.suffix == ".jpg":
                    data = archive.extractfile(entry).read()
                    if sha256(data).hexdigest() != path.stem:
                        raise ValueError(f"Corrupt evidence image {path.name}")
                    (pool/path.name).write_bytes(data)
        for role in ("live-parent","live-trial"):
            (root/role/"pictures").symlink_to(pool,target_is_directory=True)
        return compare(root,kit,HERE)


if __name__ == "__main__":
    if sys.argv[1] == "pack":
        pack(*map(Path,sys.argv[2:]))
    elif sys.argv[1] == "restore":
        print(json.dumps(restore(*map(Path,sys.argv[2:])),indent=2))
    else:
        raise SystemExit("Specify pack or restore")
