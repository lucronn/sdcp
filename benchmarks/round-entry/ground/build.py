"""Rebuild revision 14 and apply grounded gameplay and module packaging changes."""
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
BASE = "8f58da739ea49591872fb7499a49f5815a76f131fb010175b0f2c1b15b74bb71"


def build(parent, source, kit, benchmarks, output):
    first = benchmarks / "round-entry"
    root = first / "continue"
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
        assert receipt == read(root / "build.json")
        book = read(notebook)
        patch = HERE / "ground.patch"
        modules = stage / "modules"
        run(["git", "apply", "--whitespace=error", patch], cwd=modules, check=True,
            env=dict(environ, GIT_CEILING_DIRECTORIES=str(stage)))
        files = {p.name: digest(p) for p in sorted(modules.iterdir())}
        assert files.keys() == receipt["files"].keys()
        changed = {key for key, pin in files.items() if pin != receipt["files"][key]}
        assert "agent.py" in changed
        assert changed <= {"agent.py", "column_game.py", "disc_board.py", "minefield.py", "targeting.py", "directed.py"}
        for name in sorted(changed | {"column_game.py"}):
            ident = name[:-3].replace("_", "-")
            cell, = (c for c in book["cells"] if c["id"] == ident)
            data = (modules / name).read_bytes()
            compile(data, name, "exec")
            if name == "column_game.py" or cell["source"][0].startswith("# Packed Python module "):
                text = packed_source(name, data)
            else:
                text = f"%%writefile {name}\n" + data.decode()
            cell["source"] = text.splitlines(keepends=True)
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
