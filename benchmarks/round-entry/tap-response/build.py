"""Build the player from the revision 29 notebook and verify its packaged modules."""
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
BASE = "8edbdfc3343dc2ade77e1a91498a643da58dac0a36c4df555c694dd87c686170"


def build(parent, source, kit, benchmarks, output, patch=HERE / "turn.patch"):
    first = benchmarks / "round-entry"
    root = first / "score-feedback"
    helpers = run_path(str(first / "build.py"))
    digest, read, save = helpers["digest"], helpers["read"], helpers["save"]
    if output.exists():
        raise FileExistsError(output)
    output.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp) / "result"
        if digest(parent) != BASE:
            raise ValueError("Expected the original revision 29 notebook")
        assert digest(root / "build.json") == "2e4b602dc0660fffda9259082ad625b2eaa41456dece28e3f8c178985ab6f1aa"
        receipt = read(root / "build.json")
        assert receipt["notebook"] == BASE
        sys.path.insert(0, str(source))
        from notebook_imports import packed_source, python_cells

        book = read(parent)
        modules = stage / "modules"
        modules.mkdir(parents=True)
        for name, data in python_cells(book):
            assert sha256(data).hexdigest() == receipt["files"][name]
            with (modules / name).open("xb") as out:
                out.write(data)
        run(["git", "apply", "--whitespace=error", patch], cwd=modules, check=True,
            env=dict(environ, GIT_CEILING_DIRECTORIES=str(stage)))
        files = {p.name: digest(p) for p in sorted(modules.iterdir())}
        assert files.keys() == receipt["files"].keys()
        changed = {key for key, pin in files.items() if pin != receipt["files"][key]}
        assert changed == {"agent.py"}
        data = (modules / "agent.py").read_bytes()
        compile(data, "agent.py", "exec")
        cell, = (item for item in book["cells"] if item["id"] == "agent")
        cell["source"] = packed_source("agent.py", data).splitlines(keepends=True)
        notebook = stage / "sdcp-contest.ipynb"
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
    patches = cli.add_mutually_exclusive_group()
    patches.add_argument("--patch", type=lambda path: Path(path).resolve(), default=HERE / "turn.patch")
    patches.add_argument("--pilot", action="store_const", dest="patch", const=HERE / "pilot/turn.patch",
                         help="Reproduce the original zero-point trial")
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    build(**vars(args))
