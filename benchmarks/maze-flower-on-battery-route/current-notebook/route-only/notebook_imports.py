"""Resolve named imports between the Python files emitted by the contest notebook."""

import ast
from importlib import import_module
import json
from pathlib import Path
import sys


def python_cells(notebook):
    for cell in notebook["cells"]:
        head, _, body = "".join(cell.get("source", ())).partition("\n")
        if not head.startswith("%%writefile "):
            continue
        name = head.removeprefix("%%writefile ").strip()
        if name.endswith(".py"):
            if not name[:-3].isidentifier():
                raise ValueError(f"Expected a top-level Python module, got {name!r}")
            yield name, body.encode("utf-8")


def packaged_imports(stage):
    """Check exports from the actual staged modules, including method-local imports."""
    modules = {path.stem for path in stage.glob("*.py")}
    names = set()
    for path in stage.glob("*.py"):
        for node in ast.walk(ast.parse(path.read_bytes(), filename=str(path))):
            if (
                isinstance(node, ast.ImportFrom)
                and node.level == 0
                and node.module in modules
            ):
                names.update(
                    (node.module, item.name) for item in node.names if item.name != "*"
                )
    missing = []
    for module, name in sorted(names):
        implementation = import_module(module)
        if Path(implementation.__file__).resolve().parent != stage.resolve():
            raise RuntimeError(f"{module} came from outside the notebook")
        if not hasattr(implementation, name):
            missing.append(f"{module}.{name}")
    return dict(named_imports=len(names), missing=missing)


if __name__ == "__main__":
    stage = Path(sys.argv[1]).resolve()
    sys.path.insert(0, str(stage))
    result = packaged_imports(stage)
    print(json.dumps(result))
    raise SystemExit(bool(result["missing"]))
