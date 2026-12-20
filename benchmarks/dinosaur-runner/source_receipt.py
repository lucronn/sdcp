"""Record native builds, staged source and the selected contest notebook."""

import json
import sys
from hashlib import sha256
from pathlib import Path


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def snapshot(project, study, short_build, landing_build):
    current = project / "runs/verified-notebooks/current.ipynb"
    selected = digest(current)
    assert current.readlink() == Path("by-sha256") / (selected + ".ipynb")
    stages = {}
    for role, directory, normal in (
        ("candidate", "project", short_build),
        ("landing", "landing-project", landing_build),
    ):
        root = study / directory
        stages[role] = dict(
            notebook=digest(normal),
            agent=digest(root / "agent.py"),
            builder=digest(root / "build_submission.py"),
        )
        assert stages[role]["notebook"] == digest(study / (role + ".ipynb"))
    book = json.loads(current.read_bytes())
    (cell,) = [c for c in book["cells"] if c["id"] == "agent"]
    header, contents = "".join(cell["source"]).split("\n", 1)
    assert header == "%%writefile agent.py"
    return dict(
        selected=selected,
        selected_agent=sha256(contents.encode()).hexdigest(),
        editable_agent=digest(project / "agent.py"),
        builder=digest(project / "build_submission.py"),
        stages=stages,
    )


if __name__ == "__main__":
    print(json.dumps(snapshot(*map(Path, sys.argv[1:])), indent=2))
