"""Build an offline contest player from the issue 383 notebook and a source patch."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from subprocess import run
import sys
from tempfile import TemporaryDirectory


PARENT = "d7a1b12d8bd3e7e3bc58725463419c323e63ae9aeafc5c541d06d4921c463114"
SEARCH = "0ed8812204b07653167ae5fc4152b613ce0d405247b7d71ae414a7add8d3e74c"
RELEASE = "74f5ff0be189bd87abca610dff5d48040c83b156e17f017cf2ecc44571d29b0f"


def build(parent, source, kit, benchmarks, output):
    payload = parent.read_bytes()
    if sha256(payload).hexdigest() != PARENT:
        raise ValueError("Wrong base notebook")
    sys.path.insert(0, str(source.resolve()))
    from notebook_imports import packed_source, python_cells

    book = json.loads(payload)
    modules = dict(python_cells(book))
    changed = []
    patch = Path(__file__).with_name("openings.patch").resolve()
    with TemporaryDirectory() as scratch:
        root = Path(scratch)
        for name, content in modules.items():
            (root / name).write_bytes(content)
        run(["git", "apply", "--whitespace=error", str(patch)], cwd=root, check=True)
        for name in sorted(modules):
            data = (root / name).read_bytes()
            if data == modules[name]:
                continue
            changed.append(name)
            cell, = (c for c in book["cells"] if c["id"] == Path(name).stem.replace("_", "-"))
            header = f"%%writefile {name}\n"
            body = header + data.decode() if cell["source"][0] == header else packed_source(name, data)
            cell["source"] = body.splitlines(keepends=True)
            modules[name] = data
    updated = (json.dumps(book, indent=1) + "\n").encode()
    expected = {"agent.py", "column_game.py", "disc_board.py", "minefield.py", "targeting.py", "thrust_flight.py"}
    if set(changed) != expected or dict(python_cells(json.loads(updated))) != modules:
        raise ValueError("Module round trip differs")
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
    receipt = dict(mode="opening-actions", planner="endings", release=RELEASE, parent=PARENT,
                   notebook=sha256(updated).hexdigest(), search=SEARCH, changed=changed,
                   patch=sha256(patch.read_bytes()).hexdigest(), size=len(updated),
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
