"""Build the shared-reader participant from the pinned native-size restart source."""
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent


def build(parent, kit, output):
    pins=json.loads((HERE.parent/"package.json").read_bytes())
    if sha256(parent.read_bytes()).hexdigest()!=pins["source"]:
        raise ValueError("Expected native-flight-restart source")
    apply=run_path(str(HERE/"apply_reader.py"))["apply"]
    pack=run_path(str(HERE.parents[1]/"build.py"))["build"]
    with TemporaryDirectory() as temp,tarfile.open(parent) as archive:
        code=Path(temp)/"agent.py"
        code.write_bytes(archive.extractfile("agent.py").read())
        apply(code)
        return pack(parent,kit,output,base=HERE.parent,updates={code:"agent.py",
                    HERE/"test_shared_labels.py":"tests/test_shared_labels.py"})


if __name__=="__main__":
    print(json.dumps(build(*map(Path,sys.argv[1:])),indent=2))
