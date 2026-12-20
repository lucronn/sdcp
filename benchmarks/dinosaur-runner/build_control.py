"""Build the start-only comparison from the installed contest notebook."""

import argparse
import ast
import json
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent / "racing-health/color-planes/owned/candidate.ipynb"


def build(parent, out):
    policy = parent.read_bytes()
    expected = json.loads((HERE / "protocol.json").read_bytes())
    assert sha256(policy).hexdigest() == expected["notebook"]
    book = json.loads(policy)
    (cell,) = [c for c in book["cells"] if c["id"] == "agent"]
    header, source = "".join(cell["source"]).split("\n", 1)
    assert (
        header == "%%writefile agent.py"
        and sha256(source.encode()).hexdigest() == expected["agent"]
    )
    (cls,) = [
        n
        for n in ast.parse(source).body
        if isinstance(n, ast.ClassDef) and n.name == "Runner"
    ]
    (method,) = [
        n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == "decide"
    ]
    lines = source.splitlines(keepends=True)
    lines[method.body[0].lineno - 1 : method.end_lineno] = [
        '        return "skip", {}\n'
    ]
    source = "".join(lines)
    compile(source, "agent.py", "exec")
    cell["source"] = (header + "\n" + source).splitlines(keepends=True)
    data = (json.dumps(book, indent=1) + "\n").encode()
    with out.open("xb") as stream:
        stream.write(data)
    return dict(
        notebook=sha256(data).hexdigest(), agent=sha256(source.encode()).hexdigest()
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    p.add_argument("--parent", type=Path, default=PARENT)
    a = p.parse_args()
    print(json.dumps(build(a.parent, a.output), indent=2))
