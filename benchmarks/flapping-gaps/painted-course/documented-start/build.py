"""Build the shared start-key trial from the frozen flight measurement package."""
from pathlib import Path
from runpy import run_path
import json
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
WINDOW = HERE.parents[1] / "court-and-opening/flap-window"


def build(parent, kit, output):
    pack=run_path(str(WINDOW/"build.py"))["build"]
    with TemporaryDirectory() as folder, tarfile.open(parent) as archive:
        src=Path(folder)
        for name in ("agent.py","flap_flight.py"):
            (src/name).write_bytes(archive.extractfile(name).read())
        run_path(str(HERE/"apply.py"))["apply"](src)
        return pack(parent,kit,output,base=HERE.parent,updates={
            src/"agent.py":"agent.py",src/"flap_flight.py":"flap_flight.py",
            HERE/"test_shared_flight_key.py":"tests/test_shared_flight_key.py"})


if __name__=="__main__":
    print(json.dumps(build(*map(Path,sys.argv[1:])),indent=2))
