"""Apply the two entry-reader changes in order and verify every decoded source file."""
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
BASE = "2a314a4b18427c76ea9c05a2ef5f4d34b7dc44531649adc6d032b6630bbbf0b6"
CHANGED = {"agent.py", "column_game.py", "directed.py", "disc_board.py"}


def build(parent, source, kit, benchmarks, output):
    root = benchmarks / "round-entry"
    prior = run_path(str(root / "build.py"))
    digest, read, save = prior["digest"], prior["read"], prior["save"]
    if output.exists():
        raise FileExistsError(output)
    output.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp) / "result"
        prior["build"](parent, source, kit, benchmarks, stage)
        from notebook_imports import packed_source, python_cells

        notebook = stage / "sdcp-contest.ipynb"
        assert digest(notebook) == BASE
        receipt = read(stage / "build.json")
        assert receipt == read(root / "build.json")
        book = read(notebook)
        patch = HERE / "recovery.patch"
        modules = stage / "modules"
        run(["git", "apply", "--whitespace=error", patch], cwd=modules, check=True,
            env=dict(environ, GIT_CEILING_DIRECTORIES=str(stage)))
        files = {p.name: digest(p) for p in sorted(modules.iterdir())}
        assert files.keys() == receipt["files"].keys()
        assert {key for key, pin in files.items() if pin != receipt["files"][key]} == CHANGED
        for name in sorted(CHANGED):
            ident = name[:-3].replace("_", "-")
            cell, = (c for c in book["cells"] if c["id"] == ident)
            data = (modules / name).read_bytes()
            compile(data, name, "exec")
            assert cell["source"][0] == f"%%writefile {name}\n"
            # Use the existing lossless module writer to keep the notebook under the upload limit.
            text = packed_source(name, data) if name == "disc_board.py" else f"%%writefile {name}\n" + data.decode()
            cell["source"] = text.splitlines(keepends=True)
        notebook.write_text(json.dumps(book, indent=1) + "\n")
        assert {k: sha256(v).hexdigest() for k, v in python_cells(read(notebook))} == files
        checker = run_path(str(benchmarks / "notebook-receipts/check_imports.py"))
        imports = checker["check"](modules, kit, benchmarks)
        assert not imports["errors"]
        save(stage / "imports.json", imports)
        receipt["patches"]["recovery.patch"] = digest(patch)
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
