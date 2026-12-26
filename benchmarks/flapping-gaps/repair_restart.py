"""Restore the documented restart in the development fixture; keep its original bytes separately."""
from hashlib import sha256
import json
from pathlib import Path
import shutil


def repair(source, dest):
    manifest=json.loads((source/"source.json").read_bytes())
    if (manifest["repository"],manifest["commit"])!=("tadashi6x6/fantastic-potato","9f51c0ddc71e4fb95023580a64fda4df9929d413"):
        raise ValueError("Unexpected development fixture")
    shutil.copytree(source,dest,ignore=shutil.ignore_patterns("__pycache__","*.pyc"))
    entry=dest/"assets/course/index.html"
    data=entry.read_bytes()
    if sha256(data).hexdigest()!=manifest["files"]["index.html"]:
        raise ValueError("Unexpected entry file")
    marker=b"                frameCount = 0;"
    if data.count(marker)!=1:
        raise ValueError("Unexpected restart branch")
    data=data.replace(marker,marker+b"\n                requestAnimationFrame(gameLoop);")
    entry.write_bytes(data)
    (dest/"restart-change.json").write_text(json.dumps({
        "original":manifest["files"]["index.html"],"repaired":sha256(data).hexdigest(),
        "added":"requestAnimationFrame(gameLoop);"
    },indent=2)+"\n")


if __name__=="__main__":
    import sys
    repair(*(Path(s) for s in sys.argv[1:]))
