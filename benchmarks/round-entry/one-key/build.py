"""Build the player from the revision 27 notebook and verify its packaged modules."""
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
BASE = "0a3ab29b535d622ed94acdaca264efacff43e8151bbcf872ff370ec4441bc875"


def build(parent, source, kit, benchmarks, output):
    first = benchmarks / "round-entry"
    root = first / "board-openings"
    helpers = run_path(str(first / "build.py"))
    digest, read, save = helpers["digest"], helpers["read"], helpers["save"]
    if output.exists():
        raise FileExistsError(output)
    output.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp) / "result"
        if digest(parent) != BASE:
            raise ValueError("Expected the original revision 27 notebook")
        assert digest(root / "build.json") == "1cc3b4bc9b71a718c41cb79372c465a041e354ec43b480b9b3a3e7a3041b51b3"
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
        patch = HERE / "timing.patch"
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
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    build(**vars(args))
