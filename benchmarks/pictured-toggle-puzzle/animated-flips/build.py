"""Apply the two pictured regressions to the exact previously tested contestant."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def apply_module_patch(source, patch):
    with TemporaryDirectory() as scratch:
        script = Path(scratch)/"tile_toggle.py"
        script.write_text(source)
        subprocess.run(["patch","-p0","-i",str(patch.resolve())],cwd=scratch,stdout=subprocess.DEVNULL,check=True)
        return script.read_text()


def new_module():
    return apply_module_patch((HERE.parent/"tile_toggle.py").read_text(), HERE/"effects.patch")


def build_child(before, output, previous, patch):
    raw=before.read_bytes()
    assert sha256(raw).hexdigest()==previous["candidate"]
    book=json.loads(raw)
    module,=[c for c in book["cells"] if c["id"]=="tile-toggle"]
    header,old="".join(module["source"]).split("\n",1)
    assert header=="%%writefile tile_toggle.py" and sha256(old.encode()).hexdigest()==previous["module"]
    fresh=apply_module_patch(old, patch)
    compile(fresh,"tile_toggle.py","exec")
    module["source"]=(header+"\n"+fresh).splitlines(keepends=True)
    updated=(json.dumps(book,indent=1)+"\n").encode()
    with output.open("xb") as stream:
        stream.write(updated)
    return {"parent":previous["candidate"],"parent_agent":previous["candidate_agent"],
            "candidate":sha256(updated).hexdigest(),"candidate_agent":previous["candidate_agent"],
            "previous_module":previous["module"],"module":sha256(fresh.encode()).hexdigest(),
            "patch":sha256(patch.read_bytes()).hexdigest()}


def build(before, output):
    previous = json.loads((HERE.parent/"identity.json").read_bytes())
    return build_child(before, output, previous, HERE/"effects.patch")


if __name__=="__main__":
    print(json.dumps(build(*map(Path,sys.argv[1:])),indent=2))
