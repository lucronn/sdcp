"""Apply one policy patch to a pinned practice notebook and verify its packaged modules."""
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
PARENTS = {
    "score-feedback": ("8edbdfc3343dc2ade77e1a91498a643da58dac0a36c4df555c694dd87c686170",
                       "2e4b602dc0660fffda9259082ad625b2eaa41456dece28e3f8c178985ab6f1aa"),
    "combined": ("509ec73c2fb7e0d3987edc45656b1960cc16c8e6921b416e806f178ab83ae0e1",
                 "f17f4bf4ba6b56ab1dee8a21e836619391e1446097bfd1d50cf15f42900a39bf"),
    "paired-controls": ("cf0156ab44feef663d4ce5d7fdcbcad71ebca372c1042f531f4353a16fb05ea3",
                        "9241e5f8ebda6d8c719bd424bbe42841b7a85c4a38be57d31277363c635d3094"),
    "release-label": ("84b8f408ff66063a1bcf711d978255c5efd28121b967eb71c04bd662b8b2e082",
                      "7d148ead17fe2f98a458b6a07a953eb3f32ae65e3472ac8dd97c183287809fcd"),
    "restart-phrases": ("c81683654d1c15579ee4da5d97fe278567c49f8eb1f013a2d2bc00ad79938546",
                        "86bed35fef13135422abbdd73b7bf8fe856baf64cb916835139eb490a11b0a71"),
    "late-road-reply": ("126f1f6c57d599c4e08c39f85e48a8b904266b225f9187fc55cb06ef842f1293",
                        "982e12f7a3306f96e6514950555f5c32b8e7859877f24a3e7c7627160b77610a"),
    "round-instructions": ("647872bca94519bf361c98f37bf10a1879757ba7d7d35d6a46a54eb6cbbe0e8f",
                           "df5314c5bbad8863dca3415a60e177cb0d8cc9e3129ea7948c9981dcaacbcba9"),
}


def build(parent, source, kit, benchmarks, output, patch=HERE / "turn.patch", *, family="score-feedback"):
    first = benchmarks / "round-entry"
    root = first / family
    base, manifest = PARENTS[family]
    helpers = run_path(str(first / "build.py"))
    digest, read, save = helpers["digest"], helpers["read"], helpers["save"]
    if output.exists():
        raise FileExistsError(output)
    output.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp) / "result"
        if digest(parent) != base:
            raise ValueError(f"Expected the original {family} notebook")
        assert digest(root / "build.json") == manifest
        receipt = read(root / "build.json")
        assert receipt["notebook"] == base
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
        module = "moving_lanes.py" if family == "restart-phrases" else "agent.py"
        assert changed == {module}
        data = (modules / module).read_bytes()
        compile(data, module, "exec")
        cell_id = Path(module).stem.replace("_", "-")
        cell, = (item for item in book["cells"] if item["id"] == cell_id)
        cell["source"] = packed_source(module, data).splitlines(keepends=True)
        notebook = stage / "sdcp-contest.ipynb"
        notebook.write_text(json.dumps(book, indent=1) + "\n")
        assert {k: sha256(v).hexdigest() for k, v in python_cells(read(notebook))} == files
        imports = run_path(str(benchmarks / "notebook-receipts/check_imports.py"))["check"](modules, kit, benchmarks)
        assert not imports["errors"]
        save(stage / "imports.json", imports)
        receipt["patches"][patch.name] = digest(patch)
        receipt.update(previous=base, notebook=digest(notebook), size=notebook.stat().st_size, files=files)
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
    cli.add_argument("--base", dest="family", choices=PARENTS, default="score-feedback",
                     help="Select the parent notebook and its pinned build manifest")
    args = cli.parse_args()
    if args.family != "score-feedback" and args.patch in (HERE / "turn.patch", HERE / "pilot/turn.patch"):
        cli.error("Provide the matching --patch for this parent")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    build(**vars(args))
