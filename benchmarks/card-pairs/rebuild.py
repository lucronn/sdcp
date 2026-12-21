"""Rebuild the frozen candidate from the published, SHA-checked baseline notebook."""

import argparse
import json
import subprocess
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def rebuild(baseline, output):
    expected = json.loads((HERE / "identity.json").read_bytes())
    raw = baseline.read_bytes()
    assert sha256(raw).hexdigest() == expected["baseline"]
    book = json.loads(raw)
    cells = book["cells"]
    agent = next(c for c in cells if c["id"] == "agent")
    command, source = "".join(agent["source"]).split("\n", 1)
    with TemporaryDirectory() as temporary:
        folder = Path(temporary)
        file = folder / "agent.py"
        file.write_text(source)
        subprocess.run(
            ["patch", "-s", "-p1", "-i", str(HERE / "agent.py.patch")],
            cwd=folder,
            check=True,
        )
        assert sha256(file.read_bytes()).hexdigest() == expected["agent"]
        agent["source"] = (command + "\n" + file.read_text()).splitlines(keepends=True)
    reader = (HERE / "card_pairs.py").read_bytes()
    assert sha256(reader).hexdigest() == expected["reader"]
    pos = next(i for i, c in enumerate(cells) if c["id"] == "paddle") + 1
    cells.insert(
        pos,
        {
            "id": "card-pairs",
            "cell_type": "code",
            "metadata": {},
            "execution_count": None,
            "outputs": [],
            "source": ("%%writefile card_pairs.py\n" + reader.decode()).splitlines(
                keepends=True
            ),
        },
    )
    raw = (json.dumps(book, indent=1) + "\n").encode()
    assert sha256(raw).hexdigest() == expected["candidate"]
    output.write_bytes(raw)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("output", type=Path)
    rebuild(**vars(parser.parse_args()))
