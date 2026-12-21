"""Rebuild the frozen early-arrow notebook on top of the verified recovery player."""

import argparse
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from benchmark import materialize

EARLY_ID = "591633830300b4d46c2fc16123b3a61b83838d86e504287e44485048bc200366"


def rebuild(target):
    materialize("recovery", target)
    subprocess.run(
        ["patch", "-s", "-p0", "-i", str(HERE / "early.patch")], cwd=target, check=True
    )
    file = target / "notebook.ipynb"
    book = json.loads(file.read_bytes())
    for cell in book["cells"]:
        if cell["source"][:1] == ["%%writefile agent.py\n"]:
            cell["source"] = [
                "%%writefile agent.py\n",
                *(target / "agent.py").read_text().splitlines(True),
            ]
            break
    data = (json.dumps(book, indent=1) + "\n").encode()
    assert sha256(data).hexdigest() == EARLY_ID
    file.write_bytes(data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path)
    rebuild(parser.parse_args().target.resolve())
