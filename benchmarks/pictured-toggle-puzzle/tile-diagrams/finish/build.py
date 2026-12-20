"""Build the three frozen puzzle variants from the selected contest notebook."""

from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
SELECTED = HERE.parents[2] / "racing-health/color-planes/owned/candidate.ipynb"


def build(output):
    data = SELECTED.read_bytes()
    selected_hash = sha256(data).hexdigest()
    assert (
        selected_hash
        == "97be6f3baec97630961acdf49626a140e867b74587f95369fc4a712b97f1b018"
    )
    book = json.loads(data)
    cells = book["cells"]
    (agent,) = (c for c in cells if c["id"] == "agent")
    (group,) = (c for c in cells if c["id"] == "group-puzzle")
    header, source = "".join(agent["source"]).split("\n", 1)
    assert header == "%%writefile agent.py"
    with TemporaryDirectory() as temporary:
        path = Path(temporary) / "agent.py"
        path.write_text(source)
        subprocess.run(
            ["patch", "-s", "-p0", "-i", HERE / "integration.patch"],
            cwd=temporary,
            check=True,
        )
        patched = path.read_text()
    compile(patched, "agent.py", "exec")
    agent["source"] = (header + "\n" + patched).splitlines(keepends=True)
    tile = dict(group, id="tile-toggle", source=[])
    cells.insert(cells.index(group) + 1, tile)
    previous = runpy.run_path(str(BASE / "split-grid-lines/split_lines.py"))[
        "module_source"
    ]()
    identity = {
        "selected": selected_hash,
        "agent_sha256": sha256(patched.encode()).hexdigest(),
    }
    for role, module in (
        ("learning", previous),
        ("diagram", (HERE.parent / "tile_toggle.py").read_text()),
        ("guarded", (HERE / "tile_toggle.py").read_text()),
    ):
        if isinstance(module, bytes):
            module = module.decode()
        compile(module, "tile_toggle.py", "exec")
        tile["source"] = ("%%writefile tile_toggle.py\n" + module).splitlines(
            keepends=True
        )
        payload = (json.dumps(book, indent=1) + "\n").encode()
        with (output / (role + ".ipynb")).open("xb") as stream:
            stream.write(payload)
        identity[role] = {
            "notebook_sha256": sha256(payload).hexdigest(),
            "module_sha256": sha256(module.encode()).hexdigest(),
        }
    return identity


if __name__ == "__main__":
    print(json.dumps(build(Path(sys.argv[1])), indent=2))
