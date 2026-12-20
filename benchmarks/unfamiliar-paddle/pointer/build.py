"""Rebuild the frozen notebook by applying the public patch to its paddle cell."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory


def build(parent, patch_folder, target):
    identity = json.loads((patch_folder / "identity.json").read_bytes())
    raw = parent.read_bytes()
    assert sha256(raw).hexdigest() == identity["parent"]
    notebook = json.loads(raw)
    (cell,) = [c for c in notebook["cells"] if c["id"] == "paddle"]
    header, *lines = cell["source"]
    assert header == "%%writefile paddle.py\n"
    old = "".join(lines).encode()
    assert sha256(old).hexdigest() == identity["parent_paddle"]
    with TemporaryDirectory() as scratch:
        source = Path(scratch) / "paddle.py"
        source.write_bytes(old)
        subprocess.run(["patch", "-s", "-p1", "-i", str((patch_folder / "paddle.patch").resolve())],
                       cwd=scratch, check=True)
        new = source.read_bytes()
    assert sha256(new).hexdigest() == identity["candidate_paddle"]
    compile(new, "paddle.py", "exec")
    cell["source"] = [header, *new.decode().splitlines(keepends=True)]
    payload = (json.dumps(notebook, indent=1) + "\n").encode()
    assert sha256(payload).hexdigest() == identity["candidate"]
    with target.open("xb") as file:
        file.write(payload)
    return identity["candidate"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parent", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--patch-folder", type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    print(build(args.parent, args.patch_folder, args.output))
