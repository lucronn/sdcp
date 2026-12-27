"""Resolve named imports between the Python files emitted by the contest notebook."""

import ast
from base64 import b64decode, b64encode
from importlib import import_module
import json
from pathlib import Path
import sys
import zlib


_PACKED_HEADER = "# Packed Python module "


def _module_name(name):
    if not isinstance(name, str) or not name.endswith(".py") or not name[:-3].isidentifier():
        raise ValueError(f"Expected a top-level Python module, got {name!r}")
    return name


def _restore_cell(name, encoded):
    return (
        f"{_PACKED_HEADER}{name}\n"
        "from base64 import b64decode\n"
        "from pathlib import Path\n"
        "from zlib import decompress\n"
        f"Path({name!r}).write_bytes(decompress(b64decode('{encoded}', validate=True)))\n"
    )


def packed_source(name, body):
    """Emit an offline cell that recreates the exact original file bytes."""
    encoded = b64encode(zlib.compress(body, level=9)).decode("ascii")
    return _restore_cell(_module_name(name), encoded)


def python_cells(notebook):
    for cell in notebook["cells"]:
        source = "".join(cell.get("source", ()))
        head, _, body = source.partition("\n")
        if head.startswith(_PACKED_HEADER):
            name = _module_name(head.removeprefix(_PACKED_HEADER))
            prefix, suffix = _restore_cell(name, "|").split("|")
            if not source.startswith(prefix) or not source.endswith(suffix):
                raise ValueError(f"Unexpected source restoration cell for {name!r}")
            payload = source[len(prefix):-len(suffix)]
            yield name, zlib.decompress(b64decode(payload, validate=True))
            continue
        if head.startswith("%%writefile "):
            name = head.removeprefix("%%writefile ").strip()
            if name.endswith(".py"):
                yield _module_name(name), body.encode("utf-8")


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
