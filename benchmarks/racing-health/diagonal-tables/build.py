"""Build the registered trial from the selected source and test the resulting package."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent / "visible-bottom"
BUILDER = HERE.parents[1] / "flapping-gaps/court-and-opening/flap-window/build.py"


def build(parent, kit, output, *, prepared=False):
    pins = json.loads((PARENT / "package.json").read_bytes())
    if sha256(parent.read_bytes()).hexdigest() != pins["source"]:
        raise ValueError("Wrong parent source")
    with TemporaryDirectory() as directory:
        source = Path(directory) / "agent.py"
        with tarfile.open(parent) as archive:
            source.write_bytes(archive.extractfile("agent.py").read())
        patches = [HERE / "tables.patch"]
        updates = {source: "agent.py", HERE / "test_racing_tables.py": "tests/test_racing_tables.py"}
        if prepared:
            patches.append(HERE / "prepared/readers.patch")
            updates[HERE / "prepared/test_prepared_readers.py"] = "tests/test_prepared_readers.py"
        for patch in patches:
            subprocess.run(["patch", "-p1", "-i", patch], cwd=directory, check=True)
        return run_path(str(BUILDER))["build"](parent, kit, output, base=PARENT, updates=updates)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("parent", "kit", "output"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--prepared", action="store_true")
    args = cli.parse_args()
    result = build(args.parent.resolve(), args.kit.resolve(), args.output.resolve(), prepared=args.prepared)
    print(json.dumps(result, indent=2))
