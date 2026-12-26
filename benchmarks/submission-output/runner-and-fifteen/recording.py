"""Retain the original organizer packets and cameras, deduplicating identical JPEGs."""
import argparse
from pathlib import Path
import tarfile


def archive(circuit, output):
    with tarfile.open(output,"x:gz",compresslevel=1) as out:
        seen={}
        def add(path):
            name=path.relative_to(circuit).as_posix()
            info=tarfile.TarInfo(name)
            info.mode=0o644
            if path.suffix==".jpg" and path.name in seen:
                info.type=tarfile.LNKTYPE
                info.linkname=seen[path.name]
                out.addfile(info)
            else:
                info.size=path.stat().st_size
                with path.open("rb") as f: out.addfile(info,f)
                if path.suffix==".jpg": seen[path.name]=name
        for name in ("practice.json","gga_run_details.json","episode-camera.json","submission.parquet","notebook/listening.json"):
            add(circuit/name)
        for folder in sorted((circuit/"games").iterdir()):
            for name in ("practice.json","camera-requests.jsonl","pictures.json","turns.jsonl"):
                add(folder/name)
            for picture in sorted((folder/"pictures").glob("*.jpg")): add(picture)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("circuit",type=Path);p.add_argument("output",type=Path)
    a=p.parse_args();archive(a.circuit,a.output)
