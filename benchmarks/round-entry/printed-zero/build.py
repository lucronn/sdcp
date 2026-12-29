"""Build the player from revision 25 and verify its packaged modules."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from os import environ
from pathlib import Path
from runpy import run_path
from subprocess import run
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
BASE = "08902042881f9fe1a0fea7072a4054d6b7a36ef5c5459c5b2a0bd2e6bc562855"


def build(parent, source, kit, benchmarks, output):
    first = benchmarks / "round-entry"
    root = HERE.parent / "jump-label"
    helpers = run_path(str(first / "build.py"))
    digest, read, save = helpers["digest"], helpers["read"], helpers["save"]
    if output.exists():
        raise FileExistsError(output)
    output.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp) / "result"
        run_path(str(root / "build.py"))["build"](parent, source, kit, benchmarks, stage)
        from notebook_imports import packed_source, python_cells

        notebook = stage / "sdcp-contest.ipynb"
        assert digest(notebook) == BASE
        receipt = read(stage / "build.json")
        assert digest(stage / "build.json") == "5312a7fe12f87eb5f0ccab06ace6d9a2e5f9a48a7710e0106647886de3d5f3b7"
        book = read(notebook)
        patch = HERE / "printed-zero.patch"
        modules = stage / "modules"
        run(["git", "apply", "--whitespace=error", patch], cwd=modules, check=True,
            env=dict(environ, GIT_CEILING_DIRECTORIES=str(stage)))
        files = {p.name: digest(p) for p in sorted(modules.iterdir())}
        assert files.keys() == receipt["files"].keys()
        changed = {key for key, pin in files.items() if pin != receipt["files"][key]}
        assert changed == {"minefield.py"}
        data = (modules / "minefield.py").read_bytes()
        compile(data, "minefield.py", "exec")
        cell, = (item for item in book["cells"] if item["id"] == "minefield")
        cell["source"] = packed_source("minefield.py", data).splitlines(keepends=True)
        notebook.write_text(json.dumps(book, indent=1) + "\n")
        assert {k: sha256(v).hexdigest() for k, v in python_cells(read(notebook))} == files
        imports = run_path(str(benchmarks / "notebook-receipts/check_imports.py"))["check"](modules, kit, benchmarks)
        assert not imports["errors"]
        save(stage / "imports.json", imports)
        receipt["patches"][patch.name] = digest(patch)
        receipt.update(previous=BASE, notebook=digest(notebook), size=notebook.stat().st_size, files=files)
        save(stage / "build.json", receipt)
        stage.rename(output)
        print(receipt["notebook"])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("parent", "source", "kit", "benchmarks", "output"):
        cli.add_argument(field, type=lambda path: Path(path).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    build(**vars(args))
