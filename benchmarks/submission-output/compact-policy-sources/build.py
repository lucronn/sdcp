"""Build a candidate from the source of the selected ring notebook."""
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
PARENT = BENCH / "ring-stacking/confirmed-moves"

BEFORE = """def code_cell(cell_id, source):
    return dict(id=cell_id, cell_type='code', metadata={}, execution_count=None,
                outputs=[], source=source.splitlines(keepends=True))"""
AFTER = """PACKED_POLICIES = {"corridor", "moving-lanes", "flap-flight", "minefield", "paddle"}


def code_cell(cell_id, source):
    if cell_id in PACKED_POLICIES:
        from notebook_imports import packed_source
        header, _, body = source.partition("\\n")
        name = header.removeprefix("%%writefile ")
        source = packed_source(name, body.encode("utf-8"))
    return dict(id=cell_id, cell_type='code', metadata={}, execution_count=None,
                outputs=[], source=source.splitlines(keepends=True))"""


def revise(source):
    if source.count(BEFORE) != 1:
        raise ValueError("The original notebook cell builder changed")
    return source.replace(BEFORE, AFTER)


def build(archive, kit, dest):
    pin = json.loads((PARENT / "package.json").read_bytes())
    if sha256(archive.read_bytes()).hexdigest() != pin["source"]:
        raise ValueError("Expected the selected practice source archive")
    with tarfile.open(archive) as src:
        builder = revise(src.extractfile("build_submission.py").read().decode("utf-8"))
    pack = run_path(str(BENCH / "flapping-gaps/court-and-opening/flap-window/build.py"))["build"]
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "build_submission.py"
        path.write_text(builder)
        return pack(archive, kit, dest, base=PARENT, updates={path:"build_submission.py",
                    HERE/"notebook_imports.py":"notebook_imports.py",
                    HERE/"test_packed_policy_source.py":"tests/test_packed_policy_source.py"})


if __name__ == "__main__":
    print(json.dumps(build(*(Path(arg).resolve() for arg in sys.argv[1:])),indent=2))
