"""Prepare the ordinary project builder and tests in a separate checkout for qualification."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


def stage(project, notebook, native, destination):
    destination.mkdir()
    for file in project.iterdir():
        if file.is_file() and file.suffix in {
            ".py",
            ".c",
            ".so",
            ".html",
            ".png",
            ".json",
        }:
            shutil.copy2(file, destination / file.name)
    for name in ("tests", "practice_assets"):
        shutil.copytree(
            project / name,
            destination / name,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
        )
    for file in native.glob("*.so"):
        shutil.copy2(file, destination / file.name)
    data = notebook.read_bytes()
    for cell in json.loads(data)["cells"]:
        text = "".join(cell["source"])
        if text.startswith("%%writefile "):
            magic, source = text.split("\n", 1)
            name = magic.removeprefix("%%writefile ")
            assert Path(name).name == name and name.endswith(".py")
            (destination / name).write_text(source)
    builder = destination / "build_submission.py"
    text = builder.read_text()
    witness = "    floods = Path(__file__).with_name('flood_puzzle.py').read_text(encoding='utf-8')"
    cell = "            code_cell('flood-puzzle', '%%writefile flood_puzzle.py\\n' + floods),"
    assert text.count(witness) == text.count(cell) == 1
    include = "\n    paddle = Path(__file__).with_name('paddle.py').read_text(encoding='utf-8')"
    emit = "\n            code_cell('paddle', '%%writefile paddle.py\\n' + paddle),"
    assert text.count(include) == text.count(emit) <= 1
    if include not in text:
        text = text.replace(witness, witness + include).replace(cell, cell + emit)
    builder.write_text(text)
    with TemporaryDirectory() as tmp:
        output = Path(tmp) / "submission.ipynb"
        subprocess.run([sys.executable, str(builder), str(output)], check=True)
        assert output.read_bytes() == data
    return {
        "rebuilt_notebook": sha256(data).hexdigest(),
        "builder_before": sha256(
            (project / "build_submission.py").read_bytes()
        ).hexdigest(),
        "builder_after": sha256(builder.read_bytes()).hexdigest(),
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for label in ("project", "notebook", "native", "destination"):
        p.add_argument(label, type=Path)
    a = p.parse_args()
    print(json.dumps(stage(a.project, a.notebook, a.native, a.destination), indent=2))
