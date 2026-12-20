"""Rebuild the Flip participant from the current selected notebook and the published reader."""

from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
PARENT = HERE.parents[3] / "decision-timing/maze-room-lifetime/selected.ipynb"


def digest(data):
    return sha256(data).hexdigest()


def build(output):
    payload = PARENT.read_bytes()
    assert (
        digest(payload)
        == "4b33ec6e089465139122f3b02b9bd39338fea9065770522f820943f72aa1cef4"
    )
    book = json.loads(payload)
    cells = book["cells"]
    (agent,) = (c for c in cells if c["id"] == "agent")
    (group,) = (c for c in cells if c["id"] == "group-puzzle")
    header, source = "".join(agent["source"]).split("\n", 1)
    assert header == "%%writefile agent.py" and all(
        c["id"] != "tile-toggle" for c in cells
    )
    with TemporaryDirectory() as scratch:
        path = Path(scratch) / "agent.py"
        path.write_text(source)
        subprocess.run(
            ["patch", "-s", "-F", "0", "-p0", "-i", HERE.parent / "integration.patch"],
            cwd=scratch,
            check=True,
        )
        updated = path.read_text()
    module = (HERE.parent / "tile_toggle.py").read_bytes()
    assert (
        digest(module)
        == "f78f25326c203d178c8291745c18798fc66994c99c321506f399d9e2ece27cd3"
    )
    compile(updated, "agent.py", "exec")
    agent["source"] = (header + "\n" + updated).splitlines(keepends=True)
    tile = dict(
        group,
        id="tile-toggle",
        source=("%%writefile tile_toggle.py\n" + module.decode()).splitlines(
            keepends=True
        ),
    )
    cells.insert(cells.index(group) + 1, tile)
    result = (json.dumps(book, indent=1) + "\n").encode()
    with output.open("xb") as file:
        file.write(result)
    return dict(
        parent=digest(payload),
        selected=digest(payload),
        parent_agent=digest(source.encode()),
        selected_agent=digest(source.encode()),
        candidate=digest(result),
        agent=digest(updated.encode()),
        candidate_agent=digest(updated.encode()),
        module=digest(module),
        parent_module=None,
    )


if __name__ == "__main__":
    import sys

    print(json.dumps(build(Path(sys.argv[1])), indent=2))
