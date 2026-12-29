"""Apply the warehouse reader change to the pinned firing repair notebook."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from subprocess import run
import sys
from tempfile import TemporaryDirectory


PARENT = "0a74de47d43b65f534b54419da38b63f971e3f30b15701a0f7b1cd7cababd88e"
NAME = "crate_puzzle.py"
PATCH = Path(__file__).resolve().with_name("constraints.patch")


def build(parent, source, kit, benchmarks, output):
    if output.exists():
        raise FileExistsError(output)
    data = parent.read_bytes()
    if sha256(data).hexdigest() != PARENT:
        raise ValueError("Expected the firing repair notebook from issue 395")
    sys.path.insert(0, str(source))
    from notebook_imports import packed_source, python_cells

    book = json.loads(data)
    original = dict(python_cells(book))
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as temp:
        stage = Path(temp)
        modules = stage / "modules"
        modules.mkdir()
        for name, body in original.items():
            (modules / name).write_bytes(body)
        run(["git", "apply", "--whitespace=error", PATCH], cwd=modules, check=True)
        revised = (modules / NAME).read_bytes()
        assert revised != original[NAME]
        compile(revised, NAME, "exec")
        cell, = (item for item in book["cells"] if item["id"] == "crate-puzzle")
        header = f"%%writefile {NAME}\n"
        script = header + revised.decode() if cell["source"][0] == header else packed_source(NAME, revised)
        cell["source"] = script.splitlines(keepends=True)
        encoded = (json.dumps(book, indent=1) + "\n").encode()
        contents = dict(python_cells(json.loads(encoded)))
        assert contents == original | {NAME: revised}
        files = {path.name: path.read_bytes() for path in modules.iterdir()}
        assert files == contents
        report = run_path(str(benchmarks / "notebook-receipts/check_imports.py"))["check"](modules, kit, benchmarks)
        assert not report["errors"]
        release = json.loads((benchmarks / "number-instructions/build.json").read_bytes())
        receipt = dict(parent=PARENT, notebook=sha256(encoded).hexdigest(), size=len(encoded),
                       patch=sha256(PATCH.read_bytes()).hexdigest(), changed=[NAME],
                       mode=release["mode"], release=release["release"],
                       files={k: sha256(v).hexdigest() for k, v in contents.items()})
        (stage / "sdcp-contest.ipynb").write_bytes(encoded)
        for filename, record in (("imports.json", report), ("build.json", receipt)):
            (stage / filename).write_text(json.dumps(record, indent=2) + "\n")
        stage.rename(output)
    print(receipt["notebook"], len(book["cells"]), "cells", len(contents), "modules")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for item in ("parent", "source", "kit", "benchmarks", "output"):
        cli.add_argument(item, type=lambda arg: Path(arg).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    build(**vars(args))
