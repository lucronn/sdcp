"""Rebuild the two previously verified source edits together from three frozen notebooks."""

import difflib
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


def read_source(path, expected):
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == expected["notebook"]
    payload = json.loads(raw)
    cells = [cell for cell in payload["cells"] if cell["id"] == "agent"]
    assert len(cells) == 1
    cell = cells[0]
    magic, source = "".join(cell["source"]).split("\n", 1)
    assert (
        magic == "%%writefile agent.py"
        and sha256(source.encode()).hexdigest() == expected["agent"]
    )
    cell["source"] = []
    return source, payload


def build(project, stairs_notebook, foundation, output):
    frozen = json.loads(foundation.read_bytes())["inputs"]
    registry = project / "runs/verified-notebooks/by-sha256"
    sources = {}
    structures = []
    for role, digest in frozen.items():
        path = (
            stairs_notebook
            if role == "stairs"
            else registry / (digest["notebook"] + ".ipynb")
        )
        source, shell = read_source(path, digest)
        sources[role] = source
        structures.append(shell)
    assert structures[0] == structures[1] == structures[2]
    with TemporaryDirectory() as work:
        for name, source in sources.items():
            (Path(work) / name).write_bytes(source.encode())

        def merge(first, last):
            return subprocess.check_output(
                ["git", "merge-file", "-p", first, "ancestor", last], cwd=work
            )

        merged = merge("selected", "stairs")
        assert merged == merge("stairs", "selected")
    source = merged.decode()
    assert source not in sources.values()
    sys.path.insert(0, str(project))
    from build_submission import build_notebook

    notebook = (json.dumps(build_notebook(source), indent=1) + "\n").encode()
    candidate = sha256(notebook).hexdigest()
    current = frozen["selected"]
    assert (
        json.dumps(build_notebook(sources["selected"]), indent=1) + "\n"
    ).encode() == (registry / (current["notebook"] + ".ipynb")).read_bytes()
    old = sources["selected"].splitlines(keepends=True)
    changes = difflib.unified_diff(
        old,
        source.splitlines(keepends=True),
        fromfile="a/agent.py",
        tofile="b/agent.py",
        n=0,
    )
    identity = {
        "selected": current["notebook"],
        "selected_agent": current["agent"],
        "candidate": candidate,
        "candidate_agent": sha256(merged).hexdigest(),
    }
    output.mkdir()
    (output / "agent.py").write_bytes(merged)
    (output / "candidate.ipynb").write_bytes(notebook)
    (output / "candidate.patch").write_text("".join(changes))
    (output / "identity.json").write_text(json.dumps(identity, indent=2) + "\n")
    print(json.dumps(identity))


if __name__ == "__main__":
    build(*map(lambda arg: Path(arg).resolve(), sys.argv[1:]))
