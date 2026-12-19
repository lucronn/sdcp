"""Build a contestant notebook from the frozen parent and these two source files."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
PARENT = json.loads((HERE / "protocol.json").read_bytes())["parent"]


def build(parent, destination):
    raw = parent.read_bytes()
    assert sha256(raw).hexdigest() == PARENT
    notebook = json.loads(raw)
    cells = notebook["cells"]
    agent, = [cell for cell in cells if cell["id"] == "agent"]
    group, = [cell for cell in cells if cell["id"] == "group-puzzle"]
    header, code = "".join(agent["source"]).split("\n", 1)
    assert header == "%%writefile agent.py"
    with TemporaryDirectory() as directory:
        script = Path(directory) / "agent.py"
        script.write_text(code)
        subprocess.run(["patch", "-p0", "-i", str(HERE / "integration.patch")], cwd=directory,
                       check=True, stdout=subprocess.DEVNULL)
        patched = script.read_text()
    source = (HERE / "tile_toggle.py").read_text()
    compile(patched, "agent.py", "exec")
    compile(source, "tile_toggle.py", "exec")
    agent["source"] = (header + "\n" + patched).splitlines(keepends=True)
    cells.insert(cells.index(group)+1, dict(group, id="tile-toggle", execution_count=None, outputs=[],
                 source=("%%writefile tile_toggle.py\n" + source).splitlines(keepends=True)))
    payload = (json.dumps(notebook, indent=1) + "\n").encode()
    with destination.open("xb") as output:
        output.write(payload)
    return {"parent": PARENT, "parent_agent": sha256(code.encode()).hexdigest(),
            "candidate": sha256(payload).hexdigest(), "candidate_agent": sha256(patched.encode()).hexdigest(),
            "module": sha256(source.encode()).hexdigest(),
            "patch": sha256((HERE / "integration.patch").read_bytes()).hexdigest()}


if __name__ == "__main__":
    print(json.dumps(build(*map(Path, sys.argv[1:])), indent=2))
