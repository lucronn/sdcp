"""Archive each original JPEG once while preserving the runnable evidence directory layout."""
from hashlib import sha256
import gzip
from io import BytesIO
import json
from pathlib import Path
import tarfile

HERE=Path(__file__).resolve().parent

def pack(root,out,folders=None):
    if folders is None:
        folders={"dev-3","independent-pilot"}
        for file in ("pilot-roles.json","roles.json","final-roles.json"):
            folders.update(json.loads((HERE/file).read_bytes()).values())
    stored={}
    def add(tar,path,data=None,target=None):
        header=tarfile.TarInfo(path)
        header.mode=0o644
        if target:
            header.type=tarfile.LNKTYPE
            header.linkname=target
            tar.addfile(header)
        else:
            header.size=len(data)
            tar.addfile(header,BytesIO(data))
    with out.open("xb") as dest,gzip.GzipFile(filename="",mode="wb",fileobj=dest,compresslevel=3,mtime=0) as gz:
        with tarfile.open(fileobj=gz,mode="w|") as tar:
            for name in sorted(folders):
                folder=root/name
                for jpg in sorted((folder/"pictures").glob("*.jpg")):
                    path=f"{name}/pictures/{jpg.name}"
                    raw=jpg.read_bytes()
                    if sha256(raw).hexdigest()!=jpg.stem:raise ValueError(f"Modified capture: {path}")
                    source=stored.setdefault(jpg.stem,path)
                    add(tar,path,raw if source==path else None,None if source==path else source)
                for item in ("pictures.json","camera-requests.jsonl","turns.jsonl","practice.json","submission.parquet"):
                    add(tar,name+"/"+item,(folder/item).read_bytes())
                identity=json.loads((folder/"notebook/listening.json").read_bytes())["notebook_sha256"]
                add(tar,name+"/notebook/listening.json",json.dumps({"notebook_sha256":identity}).encode())
    return {"folders":len(folders),"unique_jpegs":len(stored),"bytes":out.stat().st_size}

if __name__=="__main__":
    import sys
    print(json.dumps(pack(*(Path(s) for s in sys.argv[1:]))))
