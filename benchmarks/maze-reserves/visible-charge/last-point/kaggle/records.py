"""Retain camera receipts and reconstruct a public notebook using the verified Kaggle serialization."""

from hashlib import file_digest, sha256
import gzip
import json
from pathlib import Path
import shutil
import tarfile
from tempfile import TemporaryDirectory


def digest(path):
    with path.open("rb") as src:
        return file_digest(src,"sha256").hexdigest()


def restore_notebook(released, hosted, destination):
    if digest(released) != hosted["release_notebook"]:
        raise ValueError("Wrong public notebook")
    book = json.loads(released.read_bytes())
    for cell in book["cells"]:
        cell["source"] = "".join(cell["source"])
    raw = json.dumps(book,ensure_ascii=False,separators=(",",":")).encode()
    if sha256(raw).hexdigest() != hosted["returned_sha256"] or len(raw) != hosted["returned_bytes"]:
        raise ValueError("The public reconstruction differs from the captured hosted version")
    destination.write_bytes(raw)


def bundle(work, output, *, stock=False, maze=False):
    with TemporaryDirectory(dir=output.parent) as temp:
        root=Path(temp)
        if stock:
            shutil.copytree(work/"stock/records/current",root/"stock/current")
        if maze:
            game=work/"maze"
            folder=root/"maze"
            folder.mkdir()
            picture=json.loads((game/"practice.json").read_bytes())["practice_score"]["picture"]["image"]
            for name in ("camera.json","practice.json","gga_run_details.json","submission.parquet",picture):
                shutil.copyfile(game/name,folder/name)
            with (game/"turns.jsonl").open("rb") as src, (folder/"turns.jsonl.gz").open("wb") as packed:
                with gzip.GzipFile(fileobj=packed,mode="wb",mtime=0) as dest:
                    shutil.copyfileobj(src,dest)
        with tarfile.open(output,"x:gz",compresslevel=5) as archive:
            for f in sorted(root.rglob("*")):
                if f.is_file():archive.add(f,arcname=f.relative_to(root))
    return {"bytes":output.stat().st_size,"sha256":digest(output)}
