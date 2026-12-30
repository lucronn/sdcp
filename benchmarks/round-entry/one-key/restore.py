"""Check each emitted module in a clean directory and over stale files."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys

from IPython.core.interactiveshell import InteractiveShell


def check(benchmarks, source, lab, original, module="agent.py"):
    sys.path.insert(0, str(source))
    from notebook_imports import packed_source, python_cells

    before = json.loads(original.read_bytes())
    raw = (lab / "sdcp-contest.ipynb").read_bytes()
    after = json.loads(raw)
    build = json.loads((lab / "build.json").read_bytes())
    assert sha256(original.read_bytes()).hexdigest() == build["previous"]
    assert sha256(raw).hexdigest() == build["notebook"]
    assert [c["id"] for c in before["cells"]] == [c["id"] for c in after["cells"]]
    assert after["cells"][-2:] == before["cells"][-2:]
    old_modules = dict(python_cells(before))
    expected = dict(python_cells(after))
    assert expected.keys() == old_modules.keys() and len(expected) == 34
    changed = {name for name in expected if expected[name] != old_modules[name]}
    assert changed == {module}
    cell_id = Path(module).stem.replace("_", "-")
    cell, = (item for item in after["cells"] if item["id"] == cell_id)
    assert "".join(cell["source"]) == packed_source(module, expected[module])
    assert {k: sha256(v).hexdigest() for k, v in expected.items()} == build["files"]
    programs = ["".join(c["source"]) for c in after["cells"][:-2]]
    execute = run_path(str(benchmarks / "notebook-headroom/verify_cells.py"))["execute"]
    execute(InteractiveShell.instance(), programs, expected)
    return dict(notebook=build["notebook"], clean=len(expected), overwritten=len(expected),
                packed=sum(p.startswith("# Packed Python module ") for p in programs))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "source", "lab", "original"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    cli.add_argument("--module", choices=("agent.py", "moving_lanes.py"), default="agent.py")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    print(json.dumps(check(**vars(cli.parse_args())), indent=2))
