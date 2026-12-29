"""Rebuild the crossing player from the last published traffic reader."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from subprocess import run
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
PARENT = "0ae3acd2276803cbd830bd29bd5aad3a50e26875fe46eb5d672f1fc3550785f4"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def save(path, payload):
    path.write_text(json.dumps(payload, indent=2) + "\n")


def build(parent, source, kit, benchmarks, output, grammar=False):
    previous = benchmarks / "unseen-roads/repair/build.json"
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
        patches = {}
        changes = ["directions.patch", "marker.patch"]
        if grammar:
            changes.append("grammar.patch")
        for name in changes:
            path = HERE / name
            patches[name] = digest(path)
            run(["git", "apply", "--whitespace=error", path], cwd=modules, check=True)
        files = {path.name: digest(path) for path in sorted(modules.iterdir())}
        assert files.keys() == prior["files"].keys()
        assert [k for k in files if files[k] != prior["files"][k]] == ["moving_lanes.py"]
        cell, = (c for c in book["cells"] if c["id"] == "moving-lanes")
        data = (modules / "moving_lanes.py").read_bytes()
        compile(data, "moving_lanes.py", "exec")
        cell["source"] = packed_source("moving_lanes.py", data).splitlines(keepends=True)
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
    cli.add_argument("--grammar", action="store_true", help="Include the follow-up instruction parser")
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    build(**vars(args))
