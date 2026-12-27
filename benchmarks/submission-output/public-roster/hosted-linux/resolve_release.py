"""Freeze the notebook and source for both hosts of one stock practice run."""
import argparse
import json
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[2]
sys.path.insert(0, str(BENCH / "submission-output"))
from sync_notebook import fetch, selected_release, verify

HISTORICAL = {
    "original": HERE / "inputs.json",
    "responsive-minefield": BENCH / "pictured-minefield/responsive-grid/stock-clock/inputs.json",
    "faster-first-maze-picture": BENCH / "first-person-maze/opening-bounds/stock-clock/inputs.json",
    "next-contact-racer": BENCH / "racing-health/next-program-clearance/stock-clock/inputs.json",
    "pictured-column-player": BENCH / "four-in-a-row/stable-install.json",
}


def selected_helpers(manifest):
    """Read the compiler inputs before execution, including optional accelerators."""
    notebook = fetch(manifest["url"])
    verify(notebook, manifest)
    cell, = [c for c in json.loads(notebook)["cells"]
             if c["cell_type"] == "code" and c["id"] == "native-helpers"]
    parser = BENCH / "submission-output/kaggle-save/packed-native/verify.py"
    _, sources = run_path(str(parser))["compiler_inputs"](cell)
    if not sources or any(Path(name).name != name or not name.endswith(".so") for name in sources):
        raise ValueError("Invalid library list in the selected notebook")
    return sorted(sources)


def resolve(choice):
    if choice == "selected":
        readme = (BENCH.parent / "README.md").read_text()
        manifest = selected_release(readme=readme, include_source=True)
    else:
        manifest = json.loads(HISTORICAL[choice].read_bytes())
    pin = {key: manifest[key] for key in ("release", "notebook", "source")}
    if choice == "selected":
        pin["native_helpers"] = selected_helpers(manifest)
    return pin


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("choice", choices=["selected", *HISTORICAL])
    print(json.dumps(resolve(parser.parse_args().choice), separators=(",", ":")))
