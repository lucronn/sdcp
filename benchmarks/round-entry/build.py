"""Rebuild the round-entry candidate from the published #397 notebook."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from subprocess import run
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
PARENT = "a0765f6014aede343ba2f5c74227fed8306bfa949d5dca54c55fe8257432b14e"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def save(path, payload):
    path.write_text(json.dumps(payload, indent=2) + "\n")


def build(parent, source, kit, benchmarks, output):
    previous = benchmarks / "road-edges/build.json"
    assert digest(previous) == PARENT
    prior = read(previous)
    assert digest(parent) == prior["notebook"]
    sys.path.insert(0, str(source))
    from notebook_imports import packed_source, python_cells

    if output.exists():
        raise FileExistsError(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as scratch:
        stage = Path(scratch) / "build"
        modules = stage / "modules"
        modules.mkdir(parents=True)
        book = read(parent)
        for name, body in python_cells(book):
            assert sha256(body).hexdigest() == prior["files"][name]
            (modules / name).write_bytes(body)
        path = HERE / "entry.patch"
        patches = {path.name: digest(path)}
        run(["git", "apply", "--whitespace=error", path], cwd=modules, check=True)
        files = {path.name: digest(path) for path in sorted(modules.iterdir())}
        assert files.keys() == prior["files"].keys()
        changed = {name for name in files if files[name] != prior["files"][name]}
        assert changed == {"agent.py", "column_game.py", "disc_board.py", "minefield.py"}
        for name in sorted(changed):
            ident = name[:-3].replace("_", "-")
            cell, = (c for c in book["cells"] if c["id"] == ident)
            data = (modules / name).read_bytes()
            compile(data, name, "exec")
            if cell["source"][0] == f"%%writefile {name}\n":
                source_text = f"%%writefile {name}\n" + data.decode()
            else:
                source_text = packed_source(name, data)
            cell["source"] = source_text.splitlines(keepends=True)
        notebook = stage / "sdcp-contest.ipynb"
        notebook.write_text(json.dumps(book, indent=1) + "\n")
        assert {k: sha256(v).hexdigest() for k, v in python_cells(read(notebook))} == files
        check = run_path(str(benchmarks / "notebook-receipts/check_imports.py"))["check"]
        imports = check(modules, kit, benchmarks)
        assert not imports["errors"]
        save(stage / "imports.json", imports)
        save(stage / "build.json", dict(parent=digest(parent), notebook=digest(notebook),
             mode=prior["mode"], release=prior["release"], patches=patches,
             size=notebook.stat().st_size, files=files))
        print(digest(notebook))
        stage.rename(output)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("parent", "source", "kit", "benchmarks", "output"):
        cli.add_argument(arg, type=lambda name: Path(name).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    build(**vars(args))
