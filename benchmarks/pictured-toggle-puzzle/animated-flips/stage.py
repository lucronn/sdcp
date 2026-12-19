"""Check the ordinary source checkout and notebook builder in isolation."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys

HERE=Path(__file__).resolve().parent


def stage(project, notebook, out, identity=HERE/"identity.json", builder_patch=HERE/"builder.patch"):
    out.mkdir()
    for path in project.iterdir():
        if path.is_file() and path.suffix in (".py",".c",".so",".html",".json",".png"):
            shutil.copy2(path,out/path.name)
    for name in ("tests", "practice_assets"):
        shutil.copytree(project/name,out/name,ignore=shutil.ignore_patterns("__pycache__"))
    report=json.loads(identity.read_bytes())
    raw=notebook.read_bytes()
    assert sha256(raw).hexdigest()==report["candidate"]
    for cell in json.loads(raw)["cells"]:
        doc="".join(cell["source"])
        if doc.startswith("%%writefile "):
            header,body=doc.split("\n",1)
            fname=header.split(" ",1)[1]
            assert Path(fname).name==fname and fname.endswith(".py")
            (out/fname).write_text(body)
    subprocess.run(["patch","-p0","-i",str(builder_patch.resolve())],cwd=out,check=True)
    subprocess.run([sys.executable,"build_submission.py","rebuilt.ipynb"],cwd=out,check=True)
    assert (out/"rebuilt.ipynb").read_bytes()==raw
    print("The ordinary project builder reproduced",report["candidate"])


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("project", "notebook", "out"):
        parser.add_argument(key, type=Path)
    parser.add_argument("--identity", type=Path, default=HERE/"identity.json")
    parser.add_argument("--builder-patch", type=Path, default=HERE/"builder.patch")
    stage(**vars(parser.parse_args()))
