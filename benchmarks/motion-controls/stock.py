"""Read the two inherited release fields from the verified parent build."""
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
import sys
from tempfile import TemporaryDirectory


def compare(benchmarks, control, starter, trial, output):
    parent = json.loads((benchmarks / "number-instructions/build.json").read_bytes())
    book = trial / "sdcp-contest.ipynb"
    receipt = json.loads((trial / "build.json").read_bytes())
    base = json.loads((benchmarks / "first-moves/build.json").read_bytes())
    assert receipt["parent"] == base["notebook"]
    assert base["parent"] == parent["notebook"]
    assert receipt["notebook"] == sha256(book.read_bytes()).hexdigest()
    for field in ("mode", "release"):
        assert field not in receipt
        receipt[field] = parent[field]
    with TemporaryDirectory() as folder:
        adapter = Path(folder)
        (adapter / "build.json").write_text(json.dumps(receipt))
        (adapter / book.name).write_bytes(book.read_bytes())
        run([sys.executable, "-B", benchmarks / "unfamiliar-game-coverage/verify_stock.py",
             benchmarks, control, starter, adapter, output], check=True)


if __name__ == "__main__":
    if len(sys.argv) != 6 or not __debug__:
        raise SystemExit("stock.py BENCHMARKS CONTROL_ZIP STARTER_RUN TRIAL OUTPUT")
    compare(*map(Path, sys.argv[1:]))
