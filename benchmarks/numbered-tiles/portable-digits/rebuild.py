"""Rebuild both public source archives and exercise the recorded tile reader with minimal Linux fonts."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

from board_profile import measure


def build(archive, source, notebook, expected):
    with tarfile.open(archive) as bundle:
        bundle.extractall(source,filter="data")
    subprocess.run([sys.executable,source/"build_submission.py",notebook],cwd=source,check=True)
    assert sha256(notebook.read_bytes()).hexdigest()==expected
    cells=json.loads(notebook.read_bytes())["cells"]
    native=next(c for c in cells if c["id"]=="native-helpers")
    subprocess.run([sys.executable,"-c","".join(native["source"])],cwd=source,check=True)


def verify(study):
    identity=json.loads((study/"frozen.json").read_bytes())
    parent=study.parents[1]/"card-pairs/brief-faces"
    assert sha256((study/"practice-source.tar.gz").read_bytes()).hexdigest()==identity["source"]
    with TemporaryDirectory() as temp:
        work=Path(temp)
        for role,archive in (("parent",parent/"practice-source.tar.gz"),("candidate",study/"practice-source.tar.gz")):
            build(archive,work/role,work/(role+".ipynb"),identity[role])
        assert (work/"candidate.ipynb").stat().st_size-(work/"parent.ipynb").stat().st_size==identity["notebook_extra_bytes"]<=32768
        empty=work/"empty";(empty/"fonts").mkdir(parents=True)
        env=dict(os.environ,XDG_DATA_DIRS=str(empty),XDG_DATA_HOME=str(empty))
        proc=subprocess.run([sys.executable,"-m","unittest","discover","-s","tests","-p","test_ordered_tiles.py"],
                          cwd=work/"candidate",env=env,capture_output=True,text=True)
        print(proc.stderr,flush=True)
        proc.check_returncode()
        assert "Ran 9 tests" in proc.stderr
        return measure(study,work/"parent.ipynb",work/"candidate.ipynb")


def save_report(result, output):
    output.write_text(json.dumps(result,indent=2)+"\n")
    print({name:(v["exact"],v["incorrect"],v["unread"]) for name,v in result["profiles"].items()})
    print("Registered archive criteria:",result["met_archive_criteria"])
    if not result["met_archive_criteria"]:
        raise SystemExit("The archived board comparison missed its registered criteria.")


if __name__ == "__main__":
    save_report(verify(Path(sys.argv[1]).resolve()), Path(sys.argv[2]))
