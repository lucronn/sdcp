"""Package the shared action feedback check and verify imports in the emitted files."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

from check_imports import check


PARENT = "5c837ec5a91d0a5af4c938bc2a501cf03dd853093e825ba2b041b4ac93c636d1"
RELEASE = "74f5ff0be189bd87abca610dff5d48040c83b156e17f017cf2ecc44571d29b0f"
CALLERS = {"odd_color.py", "ring_stack.py"}


def build(parent, source, kit, benchmarks, output):
    payload = parent.read_bytes()
    if sha256(payload).hexdigest() != PARENT:
        raise ValueError("Unexpected predecessor notebook")
    sys.path.insert(0, str(source.resolve()))
    from notebook_imports import python_cells

    book = json.loads(payload)
    original = dict(python_cells(book))
    helper = Path(__file__).with_name("action_receipt.py").read_text()
    if helper not in (source / "cave_excavation.py").read_text():
        raise ValueError("Receipt check differs from the practice implementation")
    for name in sorted(CALLERS):
        cell, = [item for item in book["cells"] if item["source"][0] == f"%%writefile {name}\n"]
        head, *lines = cell["source"]
        text = "".join(lines)
        if text.count("from cave_excavation import applied") != 1:
            raise ValueError("Unexpected delayed import in " + name)
        text = text.replace("from cave_excavation import applied", "from action_receipt import applied")
        cell["source"] = [head, *text.splitlines(keepends=True)]

    book["cells"].insert(-2, dict(id="action-receipt", cell_type="code", metadata={},
                                 execution_count=None, outputs=[],
                                 source=["%%writefile action_receipt.py\n", *helper.splitlines(keepends=True)]))
    payload = (json.dumps(book, indent=1) + "\n").encode()
    modules = dict(python_cells(json.loads(payload)))
    changed = {key for key in modules if modules[key] != original.get(key)}
    if len(modules) != 33 or changed != CALLERS | {"action_receipt.py"}:
        raise ValueError("Unexpected package contents")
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
                   changed=sorted(changed), size=len(payload),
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
