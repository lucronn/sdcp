"""Build the scoped movement reader from the qualified receipt notebook."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
from tempfile import TemporaryDirectory


PARENT = "04ed9066644e795c02a707c2cceec3800f333109ad4f1dc4721feb39f60b597a"
RELEASE = "74f5ff0be189bd87abca610dff5d48040c83b156e17f017cf2ecc44571d29b0f"


def build(parent, source, kit, benchmarks, output):
    payload = parent.read_bytes()
    if sha256(payload).hexdigest() != PARENT:
        raise ValueError("Unexpected predecessor notebook")
    sys.path.insert(0, str(source.resolve()))
    from notebook_imports import python_cells

    book = json.loads(payload)
    original = dict(python_cells(book))
    cell, = [item for item in book["cells"] if item["source"][0] == "%%writefile agent.py\n"]
    patch = Path(__file__).resolve().with_name("directions.patch")
    with TemporaryDirectory() as temporary:
        player = Path(temporary) / "agent.py"
        player.write_bytes(original["agent.py"])
        subprocess.run(["git", "apply", "--no-index", str(patch)], cwd=temporary, check=True)
        cell["source"] = [cell["source"][0], *player.read_text().splitlines(keepends=True)]

    payload = (json.dumps(book, indent=1) + "\n").encode()
    modules = dict(python_cells(json.loads(payload)))
    changed = {name for name in modules if modules[name] != original.get(name)}
    if len(modules) != 33 or changed != {"agent.py"}:
        raise ValueError("Unexpected package contents")
    check = run_path(str(benchmarks / "notebook-receipts/check_imports.py"))["check"]
    output.mkdir(parents=True, exist_ok=False)
    directory = output / "modules"
    directory.mkdir()
    for name, body in modules.items():
        compile(body, name, "exec")
        (directory / name).write_bytes(body)
    imports = check(directory, kit, benchmarks)
    (output / "imports.json").write_text(json.dumps(imports, indent=2) + "\n")
    if imports["errors"]:
        raise ValueError("Unresolved imports in the candidate")
    receipt = dict(mode="combined", release=RELEASE, parent=PARENT, notebook=sha256(payload).hexdigest(),
                   changed=sorted(changed), patch=sha256(patch.read_bytes()).hexdigest(), size=len(payload),
                   files={name: sha256(body).hexdigest() for name, body in modules.items()})
    (output / "sdcp-contest.ipynb").write_bytes(payload)
    (output / "build.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(receipt["notebook"], len(book["cells"]), "cells", len(modules), "modules")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("parent", type=Path)
    cli.add_argument("source", type=Path, help="Released bar-redraw source directory")
    cli.add_argument("kit", type=Path)
    cli.add_argument("benchmarks", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    build(args.parent, args.source, args.kit, args.benchmarks, args.output)
