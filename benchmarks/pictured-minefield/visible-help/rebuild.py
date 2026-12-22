"""Recreate both contestants from the downloadable clue-only trial and the published module."""

import json
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from probe import build as probe_notebook

HERE = Path(__file__).resolve().parent


def build(path):
    raw = (HERE.parent / "trial.ipynb").read_bytes()
    pins = json.loads((HERE / "frozen.json").read_bytes())
    assert sha256(raw).hexdigest() == pins["incumbent"]
    parent = json.loads(raw)
    (cell,) = [c for c in parent["cells"] if c["id"] == "minefield"]
    magic, _, old = "".join(cell["source"]).partition("\n")
    assert (
        magic == "%%writefile minefield.py"
        and old == (HERE.parent / "minefield.py").read_text()
    )
    source = (HERE / "minefield.py").read_text()
    assert sha256(source.encode()).hexdigest() == pins["module"]
    cell["source"] = (magic + "\n" + source).splitlines(keepends=True)
    rebuilt = (json.dumps(parent, indent=1) + "\n").encode()
    assert sha256(rebuilt).hexdigest() == pins["trial"] and rebuilt == path.read_bytes()
    with TemporaryDirectory() as temp:
        diagnostic = Path(temp) / "probe.ipynb"
        probe_notebook(diagnostic)
        assert sha256(diagnostic.read_bytes()).hexdigest() == pins["probe"]
    assert (
        sha256((HERE.parent / "fixture.json").read_bytes()).hexdigest()
        == pins["fixture"]
    )
    assert (
        sha256((HERE / "registration.md").read_bytes()).hexdigest()
        == pins["registration"]
    )
    print("Rebuilt the frozen trial from its published parent and source.")


if __name__ == "__main__":
    build(HERE / "trial.ipynb")
