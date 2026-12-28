"""Apply the minefield change to the verified board-start notebook."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from subprocess import run
import sys
from tempfile import TemporaryDirectory


PARENT = "197b1914999e7a90d29b3bc59bdc038b62f7d917918ff3003c509b8301d1efcd"
SEARCH = "0ed8812204b07653167ae5fc4152b613ce0d405247b7d71ae414a7add8d3e74c"
RELEASE = "74f5ff0be189bd87abca610dff5d48040c83b156e17f017cf2ecc44571d29b0f"


def build(parent, source, kit, benchmarks, output):
    payload = parent.read_bytes()
    if sha256(payload).hexdigest() != PARENT:
        raise ValueError("Unexpected parent release")
    sys.path.insert(0, str(source.resolve()))
    from notebook_imports import packed_source, python_cells

    book = json.loads(payload)
    modules = dict(python_cells(book))
    original = modules["minefield.py"]
    with TemporaryDirectory() as scratch:
        target = Path(scratch) / "minefield.py"
        target.write_bytes(original)
        patch = Path(__file__).with_name("reveal.patch").resolve()
        run(["git", "apply", str(patch)], cwd=scratch, check=True)
        updated_module = target.read_bytes()
    if original == updated_module:
        raise ValueError("Missing start change")
    modules["minefield.py"] = updated_module
    cell, = (c for c in book["cells"] if c["id"] == "minefield")
    cell["source"] = packed_source("minefield.py", updated_module).splitlines(keepends=True)
    updated = (json.dumps(book, indent=1) + "\n").encode()
    if dict(python_cells(json.loads(updated))) != modules:
        raise ValueError("Restored modules differ from the intended change")
    folder = output / "modules"
    folder.mkdir(parents=True)
    for name, body in modules.items():
        compile(body, name, "exec")
        (folder / name).write_bytes(body)
    check = run_path(str(benchmarks / "notebook-receipts/check_imports.py"))["check"]
    report = check(folder, kit, benchmarks)
    (output / "imports.json").write_text(json.dumps(report, indent=2) + "\n")
    if report["errors"]:
        raise ValueError("Import mismatch")
    receipt = dict(mode="combined", planner="endings", release=RELEASE, parent=PARENT,
                   notebook=sha256(updated).hexdigest(), search=SEARCH,
                   changed=["minefield.py"], size=len(updated),
                   files={key: sha256(val).hexdigest() for key, val in modules.items()})
    (output / "sdcp-contest.ipynb").write_bytes(updated)
    (output / "build.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(receipt["notebook"], len(book["cells"]), "cells", len(modules), "modules")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("parent", "source", "kit", "benchmarks", "output"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    build(args.parent, args.source, args.kit, args.benchmarks, args.output)
