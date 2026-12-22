"""Build a diagnostic copy from the exact released contest notebook."""

import argparse
import json
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
RELEASE = "8b251733f64ac75835947a9cc67aa8e477f3f64c136c3765221cd2854c338dbb"


def build(output):
    raw = (HERE.parent / "visible-help/trial.ipynb").read_bytes()
    assert sha256(raw).hexdigest() == RELEASE
    book = json.loads(raw)
    cells = book["cells"]
    mine = next(i for i, cell in enumerate(cells) if cell["id"] == "minefield")
    probe = dict(cells[mine], id="flag-finish-probe")
    probe["source"] = ["%%writefile flag_finish_probe.py\n", *(HERE / "probe.py").read_text().splitlines(True)]
    cells.insert(mine + 1, probe)
    agent = next(cell for cell in cells if cell["id"] == "agent")
    old = "from minefield import Minefield, minefield_rules"
    new = "from minefield import minefield_rules\n        from flag_finish_probe import FlagFinishProbe as Minefield"
    source = "".join(agent["source"])
    assert source.count(old) == 1
    agent["source"] = source.replace(old, new).splitlines(True)
    output.write_text(json.dumps(book, indent=1) + "\n")
    print(sha256(output.read_bytes()).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    build(parser.parse_args().output)
