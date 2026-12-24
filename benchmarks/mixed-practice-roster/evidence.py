"""Retain original camera and organizer records, sharing byte-identical JPEG files."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import tarfile


def archive(root, output):
    shared = {}
    pictures = 0
    repeated_bytes = 0
    with tarfile.open(output, "w:gz", compresslevel=1, dereference=True) as packed:
        for src in sorted(p for p in root.rglob("*") if p.is_file()):
            rel = src.relative_to(root)
            if "opening" in rel.parts or "shared" in rel.parts or "__pycache__" in rel.parts:
                continue
            if "notebook" in rel.parts and src.name not in ("listening.json","server.log"):
                continue
            info = packed.gettarinfo(str(src), arcname=rel.as_posix())
            info.mtime = info.uid = info.gid = 0
            info.uname = info.gname = ""
            if src.suffix == ".jpg":
                key = sha256(src.read_bytes()).hexdigest()
                if src.parent.name == "pictures":
                    assert src.stem == key
                pictures += 1
                if key in shared:
                    repeated_bytes += info.size
                    info.type,info.linkname,info.size = tarfile.LNKTYPE,shared[key],0
                    packed.addfile(info)
                    continue
                shared[key] = rel.as_posix()
            with src.open("rb") as stream:
                packed.addfile(info,stream)
    return dict(picture_files=pictures,unique_jpegs=len(shared),duplicate_jpeg_bytes=repeated_bytes,
                archive_bytes=output.stat().st_size,sha256=sha256(output.read_bytes()).hexdigest())


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("root",type=Path)
    cli.add_argument("output",type=Path)
    args=cli.parse_args()
    print(json.dumps(archive(args.root,args.output)))
