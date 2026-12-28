"""Build the grid alignment candidate from the verified opening notebook."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


PARENT = "387110f64ef7132929f61b52efeacd7604affcaa49d54579e28fd2eec8c18188"
RELEASE = "74f5ff0be189bd87abca610dff5d48040c83b156e17f017cf2ecc44571d29b0f"


def build(parent, source, output):
    payload = parent.read_bytes()
    if sha256(payload).hexdigest() != PARENT:
        raise ValueError("Unexpected predecessor notebook")
    sys.path.insert(0, str(source.resolve()))
    from notebook_imports import python_cells

    book = json.loads(payload)
    cell = book["cells"][0]
    header, *lines = cell["source"]
    if header != "%%writefile agent.py\n":
        raise ValueError("Missing player source")
    patch = Path(__file__).resolve().with_name("alignment.patch")
    with TemporaryDirectory() as temporary:
        player = Path(temporary) / "agent.py"
        player.write_text("".join(lines))
        subprocess.run(["git", "apply", "--no-index", str(patch)], cwd=temporary, check=True)
        cell["source"] = [header, *player.read_text().splitlines(keepends=True)]

    payload = (json.dumps(book, indent=1) + "\n").encode()
    modules = dict(python_cells(json.loads(payload)))
    for name, body in modules.items():
        compile(body, name, "exec")
    output.mkdir(parents=True, exist_ok=False)
    directory = output / "modules"
    directory.mkdir()
    for name, body in modules.items():
        (directory / name).write_bytes(body)
    receipt = dict(mode="combined", release=RELEASE, parent=PARENT, notebook=sha256(payload).hexdigest(),
                   patch=sha256(patch.read_bytes()).hexdigest(), size=len(payload),
                   files={name: sha256(body).hexdigest() for name, body in modules.items()})
    (output / "sdcp-contest.ipynb").write_bytes(payload)
    (output / "build.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(receipt["notebook"], len(book["cells"]), "cells", len(modules), "modules")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("parent", type=Path)
    cli.add_argument("source", type=Path, help="Released bar-redraw source directory")
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    build(args.parent, args.source, args.output)
