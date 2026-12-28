"""Replace exactly one native input in the qualified full-board notebook."""
from argparse import ArgumentParser
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
import zlib


PARENT = "d2fb500c476904a6804731b9eddd49c4c1fa2bce81c2663b4574421a2e8b848b"
RELEASE = "74f5ff0be189bd87abca610dff5d48040c83b156e17f017cf2ecc44571d29b0f"


def build(parent, source, kit, benchmarks, output):
    payload = parent.read_bytes()
    if sha256(payload).hexdigest() != PARENT:
        raise ValueError("Unexpected parent release")
    sys.path.insert(0, str(source.resolve()))
    from notebook_imports import python_cells

    book = json.loads(payload)
    modules = dict(python_cells(book))
    native, = (cell for cell in book["cells"] if cell["id"] == "native-helpers")
    prefix = "native_sources['disc_search_v1.so'] = "
    index, = (i for i, line in enumerate(native["source"]) if line.startswith(prefix))
    solver = Path(__file__).with_name("disc_search.c").read_bytes()
    encoded = b64encode(zlib.compress(solver, 9)).decode("ascii")
    native["source"][index] = prefix + f"zlib.decompress(base64.b64decode({encoded!r})).decode()\n"
    updated = (json.dumps(book, indent=1) + "\n").encode()
    if modules != dict(python_cells(json.loads(updated))) or updated == payload:
        raise ValueError("Expected only a new native search")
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
                   notebook=sha256(updated).hexdigest(), search=sha256(solver).hexdigest(),
                   changed=["disc_search_v1.so"], size=len(updated),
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
