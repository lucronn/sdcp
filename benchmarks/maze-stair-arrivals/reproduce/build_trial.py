"""Reproduce the staged notebook from the verified immediate parent without changing the project."""

from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys


def build(project, output, study):
    identity = json.loads((study / "identity.json").read_bytes())
    selected = (
        project
        / "runs/verified-notebooks/by-sha256"
        / (identity["selected"] + ".ipynb")
    ).read_bytes()
    assert sha256(selected).hexdigest() == identity["selected"]
    output.mkdir()
    for f in project.iterdir():
        if f.is_file() and f.suffix in (".py", ".so", ".c"):
            shutil.copy2(f, output / f.name)
    for sub in ("tests", "practice_assets"):
        shutil.copytree(
            project / sub,
            output / sub,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
        )
    parent = json.loads(selected)
    cell = next(c for c in parent["cells"] if c["id"] == "agent")
    src = cell["source"]
    content = "".join(src) if isinstance(src, list) else src
    first, body = content.split("\n", 1)
    assert (
        first == "%%writefile agent.py"
        and sha256(body.encode()).hexdigest() == identity["selected_agent"]
    )
    target = output / "agent.py"
    target.write_text(body)
    subprocess.run(
        ["git", "apply", "--unidiff-zero", str((study / "candidate.patch").resolve())],
        cwd=output,
        check=True,
    )
    candidate = target.read_text()
    assert sha256(candidate.encode()).hexdigest() == identity["candidate_agent"]
    sys.path.insert(0, str(output))
    from build_submission import build_notebook

    encoded = (json.dumps(build_notebook(candidate), indent=1) + "\n").encode()
    assert sha256(encoded).hexdigest() == identity["candidate"]
    (output / "candidate.ipynb").write_bytes(encoded)
    (output / "identity.json").write_bytes((study / "identity.json").read_bytes())
    print(identity["candidate"])


if __name__ == "__main__":
    build(*map(lambda s: Path(s).resolve(), sys.argv[1:]))
