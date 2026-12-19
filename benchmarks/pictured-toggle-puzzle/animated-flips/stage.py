"""Check the ordinary source checkout, notebook builder and contestant suite in isolation."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys

HERE=Path(__file__).resolve().parent


def stage(project, notebook, out):
    out.mkdir()
    for path in project.iterdir():
        if path.is_file() and path.suffix in (".py",".c",".so",".html",".json",".png"):
            shutil.copy2(path,out/path.name)
    for name in ("tests", "practice_assets"):
        shutil.copytree(project/name,out/name,ignore=shutil.ignore_patterns("__pycache__"))
    report=json.loads((HERE/"identity.json").read_bytes())
    raw=notebook.read_bytes()
    assert sha256(raw).hexdigest()==report["candidate"]
    for cell in json.loads(raw)["cells"]:
        doc="".join(cell["source"])
        if doc.startswith("%%writefile "):
            header,body=doc.split("\n",1)
            fname=header.split(" ",1)[1]
            assert Path(fname).name==fname and fname.endswith(".py")
            (out/fname).write_text(body)
    subprocess.run(["patch","-p0","-i",str(HERE/"builder.patch")],cwd=out,check=True)
    subprocess.run([sys.executable,"build_submission.py","rebuilt.ipynb"],cwd=out,check=True)
    assert (out/"rebuilt.ipynb").read_bytes()==raw
    print("The ordinary project builder reproduced",report["candidate"])


if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
