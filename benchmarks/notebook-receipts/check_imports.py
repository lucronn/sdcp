"""Resolve imports from a clean copy of the notebook's emitted Python files."""

import argparse
import ast
from collections import defaultdict
from contextlib import redirect_stdout
from importlib import import_module
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys


RUNTIME = {"numpy", "PIL"}
SDK = {"gga", "kaggle_evaluation"}


def check(modules, kit, benchmarks):
    """Keep the builder's sys.path and previously imported modules out of the check."""
    process = subprocess.run(
        [sys.executable, "-I", "-B", __file__, modules, kit, benchmarks, "-"],
        capture_output=True, text=True,
    )
    if process.returncode not in (0, 1) or not process.stdout:
        raise RuntimeError("Isolated notebook import check did not finish")
    return json.loads(process.stdout)


def scan(modules, kit, benchmarks):
    modules, kit = modules.resolve(), kit.resolve()
    paths = sorted(modules.glob("*.py"))
    local = {p.stem for p in paths}
    sys.path[:0] = [str(modules), str(kit)]
    roots, named, errors = set(), defaultdict(list), []
    total = nested = 0

    def error(caller, line, dependency, reason):
        errors.append(dict(caller=caller, line=line, dependency=dependency, reason=reason))

    if not paths:
        error(None, None, None, "no emitted Python files")
    for path in paths:
        if not path.stem.isidentifier() or path.resolve().parent != modules:
            error(path.name, None, path.stem, "invalid flat module")
            continue
        try:
            tree = ast.parse(path.read_bytes(), filename=path.name)
        except SyntaxError as exc:
            error(path.name, exc.lineno, None, "syntax error")
            continue
        # Some files also support package mode. Verify those sibling names against
        # the same flat files, while rejecting unguarded relative imports.
        package_only = {item for branch in ast.walk(tree) if isinstance(branch, ast.If)
                        and isinstance(branch.test, ast.Name) and branch.test.id == "__package__"
                        for item in branch.body}
        for node in ast.walk(tree):
            if not isinstance(node, (ast.Import, ast.ImportFrom)):
                continue
            total += 1
            nested += node not in tree.body
            for alias in node.names:
                source = isinstance(node, ast.ImportFrom)
                name = (node.module or "") if source else alias.name
                dependency = f"{name}.{alias.name}" if source else name
                root = name.partition(".")[0]
                location = path.name, node.lineno, dependency
                if source and node.level and not (node in package_only and node.level == 1 and name in local):
                    error(*location, "relative import in flat module")
                    continue
                roots.add(root)
                if root not in local | sys.stdlib_module_names | RUNTIME | SDK:
                    error(*location, "missing root")
                    continue
                if source and not node.level and name in local and alias.name != "*":
                    named[dependency].append(location)
                    continue
                try:
                    target = __import__(name, fromlist=[alias.name]) if source else import_module(name)
                    if root in local and Path(target.__file__).resolve() != modules / (root + ".py"):
                        error(*location, "resolved outside notebook")
                    elif root in SDK and not Path(target.__file__).resolve().is_relative_to(kit):
                        error(*location, "resolved outside organizer kit")
                    elif source and alias.name != "*" and not hasattr(target, alias.name):
                        error(*location, "missing export")
                except Exception as exc:
                    error(*location, type(exc).__name__)

    # The published reader checks each named export on the actual emitted module.
    helper = benchmarks / "submission-output/compact-policy-sources/notebook_imports.py"
    try:
        exports = run_path(str(helper))["packaged_imports"](modules)
        for dependency in exports["missing"]:
            for location in named[dependency]:
                error(*location, "missing export")
    except Exception as exc:
        error(None, None, None, f"local export check failed ({type(exc).__name__})")
    return dict(python=sys.version.split()[0], files=len(paths), imports=total,
                nested_imports=nested, named_imports=len(named), local_roots=sorted(roots & local),
                stdlib_roots=sorted(roots & sys.stdlib_module_names),
                runtime_roots=sorted(roots & RUNTIME), sdk_roots=sorted(roots & SDK), errors=errors)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("modules", "kit", "benchmarks", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    inspect = scan if sys.flags.isolated and sys.dont_write_bytecode else check
    with redirect_stdout(sys.stderr):
        result = inspect(args.modules, args.kit, args.benchmarks)
    if args.output != Path("-"):
        with args.output.open("x") as out:
            print(json.dumps(result, indent=2), file=out)
    print(json.dumps(result))
    return int(bool(result["errors"]))


if __name__ == "__main__":
    raise SystemExit(main())
