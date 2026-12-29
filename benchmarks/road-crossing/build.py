"""Build an offline contest player from the issue 396 notebook and a source patch."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from subprocess import run
import sys
from tempfile import TemporaryDirectory


PARENT = "925a276dfa56866262261966720ffab6fee5cbf7d81fff25771e3a545979df10"


def build(parent, source, kit, benchmarks, output, routes=False):
    payload = parent.read_bytes()
    if sha256(payload).hexdigest() != PARENT:
        raise ValueError("Wrong base notebook")
    sys.path.insert(0, str(source.resolve()))
    from notebook_imports import packed_source, python_cells

    book = json.loads(payload)
    modules = dict(python_cells(book))
    changed = []
    patch = Path(__file__).with_name("traffic.patch").resolve()
    with TemporaryDirectory() as scratch:
        root = Path(scratch)
        for name, content in modules.items():
            (root / name).write_bytes(content)
        run(["git", "apply", "--whitespace=error", str(patch)], cwd=root, check=True)
        if routes:
            repair = patch.with_name("route.patch")
            run(["git", "apply", "--whitespace=error", str(repair)], cwd=root, check=True)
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
    expected = {"agent.py", "moving_lanes.py"}
    if set(changed) != expected or dict(python_cells(json.loads(updated))) != modules:
        raise ValueError("Module round trip differs")
    folder = output / "modules"
    folder.mkdir(parents=True, exist_ok=False)
    for name, body in modules.items():
        compile(body, name, "exec")
        (folder / name).write_bytes(body)
    check = run_path(str(benchmarks / "notebook-receipts/check_imports.py"))["check"]
    report = check(folder, kit, benchmarks)
    (output / "imports.json").write_text(json.dumps(report, indent=2) + "\n")
    if report["errors"]:
        raise ValueError("Import mismatch")
    receipt = dict(parent=PARENT,
                   notebook=sha256(updated).hexdigest(), changed=changed,
                   patch=sha256(patch.read_bytes()).hexdigest(), size=len(updated),
                   files={key: sha256(val).hexdigest() for key, val in modules.items()})
    (output / "sdcp-contest.ipynb").write_bytes(updated)
    if routes:
        receipt["route_patch"] = sha256(repair.read_bytes()).hexdigest()
    (output / "build.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(receipt["notebook"], len(book["cells"]), "cells", len(modules), "modules")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("parent", "source", "kit", "benchmarks", "output"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--routes", action="store_true", help="Apply the post-test instruction repair")
    build(**vars(cli.parse_args()))
