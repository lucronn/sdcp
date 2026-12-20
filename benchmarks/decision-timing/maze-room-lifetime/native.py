"""Record the native notebook build, staged sources and the file selected by the registry."""

from hashlib import sha256
import json
from pathlib import Path
import sys


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def snapshot(project, study):
    current = project / "runs/verified-notebooks/current.ipynb"
    selected = digest(current)
    assert current.readlink() == Path("by-sha256") / (selected + ".ipynb")
    assert digest(study / "normal.ipynb") == digest(study / "candidate.ipynb")
    cells = json.loads(current.read_bytes())["cells"]
    (agent,) = [x for x in cells if x["id"] == "agent"]
    return dict(
        registry=selected,
        registry_agent=sha256("".join(agent["source"][1:]).encode()).hexdigest(),
        native_notebook=digest(study / "normal.ipynb"),
        native_agent=digest(study / "project/agent.py"),
        native_builder=digest(study / "project/build_submission.py"),
        editable_agent=digest(project / "agent.py"),
    )


if __name__ == "__main__":
    print(json.dumps(snapshot(*map(Path, sys.argv[1:])), indent=2))
