"""Add the directed reader to the pinned movement and targeting notebook."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys


PARENT = "fc1ad2a73c39245754a0a3fb077f8af9857a918a3a76c5971fedf20bc90e0cec"
RELEASE = "74f5ff0be189bd87abca610dff5d48040c83b156e17f017cf2ecc44571d29b0f"


def build(parent, source, output):
    original = parent.read_bytes()
    if sha256(original).hexdigest() != PARENT:
        raise ValueError("Expected the verified movement and targeting notebook")
    sys.path.insert(0, str(source))
    from build_submission import code_cell
    from notebook_imports import python_cells

    book = json.loads(original)
    cells = book["cells"]
    player = "".join(cells[0]["source"])
    init = "class UnfamiliarGame:\n    def __init__(self):\n"
    idle = "            return target_action(obs, COLOR_NAME, hue_mask, component_boxes)\n"
    if player.count(init) != 1 or player.count(idle) != 1:
        raise ValueError("Unexpected player dispatch")
    player = player.replace(init, init + "        from directed import DirectedDrag\n"
                                        "        self.drag = DirectedDrag()\n")
    player = player.replace(idle, "            gesture = self.drag.decide(obs, COLOR_NAME, hue_mask, component_boxes)\n"
                                  "            if gesture is not None:\n"
                                  "                return gesture\n" + idle)
    cells[0]["source"] = player.splitlines(keepends=True)
    reader = Path(__file__).with_name("directed.py").read_text()
    cells.insert(-2, code_cell("directed", "%%writefile directed.py\n" + reader))
    payload = (json.dumps(book, indent=1) + "\n").encode()
    modules = dict(python_cells(json.loads(payload)))
    for name, body in modules.items():
        compile(body, name, "exec")
    stage = output / "modules"
    output.mkdir(parents=True, exist_ok=False)
    stage.mkdir()
    for name, body in modules.items():
        (stage / name).write_bytes(body)
    digest = sha256(payload).hexdigest()
    receipt = dict(mode="combined", release=RELEASE, parent=PARENT, notebook=digest,
                   size=len(payload), files={name: sha256(body).hexdigest() for name, body in modules.items()})
    (output / "sdcp-contest.ipynb").write_bytes(payload)
    (output / "build.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(digest, len(cells), "cells", len(modules), "modules")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("parent", type=Path)
    cli.add_argument("source", type=Path, help="Installed source from bar-redraw")
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    build(args.parent, args.source.resolve(), args.output)
