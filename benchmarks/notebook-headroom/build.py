"""Rebuild the compact notebook from the fixed issue 374 parent."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from subprocess import run
import sys
from tempfile import TemporaryDirectory


PARENT = "76aac12877dc3e8c9271773c349aec3c96ea1f2a27ff0e8c3aea3a20c274e263"
CANDIDATE = "912e362af6460b1412b4bd34f5e206d4d48f55b92180bd7eb3a47abda1f9043f"
SEARCH = "0ed8812204b07653167ae5fc4152b613ce0d405247b7d71ae414a7add8d3e74c"
RELEASE = "74f5ff0be189bd87abca610dff5d48040c83b156e17f017cf2ecc44571d29b0f"


def patched_builder(source, patch, previous, additions):
    """Accept either state of the builder. Only patch a disposable copy."""
    path = source / "build_submission.py"
    builder = run_path(str(path))
    if builder["PACKED_POLICIES"] == previous:
        with TemporaryDirectory() as scratch:
            copy = Path(scratch) / path.name
            copy.write_bytes(path.read_bytes())
            run(["git", "apply", "--whitespace=error", str(patch)], check=True, cwd=scratch)
            builder = run_path(str(copy))
    if builder["PACKED_POLICIES"] != previous | additions:
        raise ValueError("Unexpected selection of packed cells")
    return builder["code_cell"]


def build(parent, source, kit, benchmarks, output):
    payload = parent.read_bytes()
    if sha256(payload).hexdigest() != PARENT:
        raise ValueError("Unexpected parent")
    sys.path.insert(0, str(source.resolve()))
    from notebook_imports import python_cells

    here = Path(__file__).resolve().parent
    checks = run_path(str(here / "verify_cells.py"))
    additions = checks["ADDITIONS"]
    patch = here / "builder.patch"
    encode = patched_builder(source, patch, checks["PREVIOUS"], additions)
    book = json.loads(payload)
    modules = dict(python_cells(book))
    for index, cell in enumerate(book["cells"]):
        if cell["id"] in additions:
            book["cells"][index] = encode(cell["id"], "".join(cell["source"]))
    raw = (json.dumps(book, indent=1) + "\n").encode()
    if sha256(raw).hexdigest() != CANDIDATE:
        raise ValueError("Different candidate bytes")
    if len(modules) != 34 or list(python_cells(book)) != list(modules.items()):
        raise ValueError("Restored modules differ from the original")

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
                   notebook=CANDIDATE, search=SEARCH, changed=[], changed_cells=sorted(additions),
                   patch=sha256(patch.read_bytes()).hexdigest(), size=len(raw),
                   files={key: sha256(val).hexdigest() for key, val in modules.items()})
    (output / "sdcp-contest.ipynb").write_bytes(raw)
    (output / "build.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(CANDIDATE, len(book["cells"]), "cells", len(modules), "modules")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("parent", "source", "kit", "benchmarks", "output"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    build(args.parent, args.source, args.kit, args.benchmarks, args.output)
