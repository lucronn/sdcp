"""Add a wait for the observed board arrangement to the frozen ring player."""
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
BENCH=BASE.parent


def revise(source):
    changes = (
        ("        self.last_command = None\n        self.done", "        self.last_command = None\n        self.ordered_board = None\n        self.done"),
        ("        if self.required and len(positions)", """        state = (positions, peg, board.lifted)
        if self.last_command and state == self.ordered_board and obs.frame - self.last_command[0] < 20:
            return skip
        if self.required and len(positions)"""),
        ("        self.last_photo = obs.image\n", "        self.ordered_board = state\n        self.last_photo = obs.image\n"),
    )
    for old, new in changes:
        if source.count(old) != 1:
            raise ValueError("Unexpected parent ring reader")
        source=source.replace(old,new)
    return source


def build(archive,kit,dest):
    pins=json.loads((BASE/"package.json").read_bytes())
    if sha256(archive.read_bytes()).hexdigest()!=pins["source"]:
        raise ValueError("Expected the original ring player package")
    with tarfile.open(archive) as bundle:
        text=revise(bundle.extractfile("ring_stack.py").read().decode())
    pack=run_path(str(BENCH/"flapping-gaps/court-and-opening/flap-window/build.py"))["build"]
    with TemporaryDirectory() as folder:
        module=Path(folder)/"ring_stack.py"
        module.write_text(text)
        return pack(archive,kit,dest,base=BASE,updates={module:"ring_stack.py",
                    HERE/"test_ring_receipts.py":"tests/test_ring_receipts.py"})


if __name__=="__main__":
    print(json.dumps(build(*(Path(s).resolve() for s in sys.argv[1:])),indent=2))
