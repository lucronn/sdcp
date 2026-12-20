"""Rebuild the recorded trial by changing the flood-puzzle cell of the selected notebook."""

from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import sys

HERE = Path(__file__).resolve().parent
PARENT = (
    HERE.parent
    / "pictured-toggle-puzzle/tile-diagrams/finish/current-player/candidate.ipynb"
)


def digest(data):
    return sha256(data).hexdigest()


def materialize(book, directory):
    for cell in json.loads(book.read_bytes())["cells"]:
        source = "".join(cell["source"])
        if source.startswith("%%writefile "):
            name, body = source.removeprefix("%%writefile ").split("\n", 1)
            assert name == Path(name).name
            (directory / name).write_text(body)


def build(output):
    raw = PARENT.read_bytes()
    assert (
        digest(raw)
        == "c053b16e39dea8d42f22f5070ec3204fce6f8bd693b05fa0108561bf2b4fa882"
    )
    book = json.loads(raw)
    cells = {c["id"]: c for c in book["cells"]}
    header, before = "".join(cells["flood-puzzle"]["source"]).split("\n", 1)
    assert header == "%%writefile flood_puzzle.py"
    with TemporaryDirectory() as tmp:
        source = Path(tmp) / "flood_puzzle.py"
        source.write_text(before)
        subprocess.run(
            ["patch", "-s", "-F", "0", "-p0", "-i", HERE / "delivery.patch"],
            cwd=tmp,
            check=True,
        )
        after = source.read_text()
    compile(after, "flood_puzzle.py", "exec")
    cells["flood-puzzle"]["source"] = (header + "\n" + after).splitlines(keepends=True)
    result = (json.dumps(book, indent=1) + "\n").encode()
    with output.open("xb") as f:
        f.write(result)
    agent = digest("".join(cells["agent"]["source"][1:]).encode())
    tile = digest("".join(cells["tile-toggle"]["source"][1:]).encode())
    return dict(
        parent=digest(raw),
        selected=digest(raw),
        parent_agent=agent,
        selected_agent=agent,
        candidate=digest(result),
        agent=agent,
        candidate_agent=agent,
        parent_module=digest(before.encode()),
        module=digest(after.encode()),
        tile_module=tile,
    )


if __name__ == "__main__":
    print(json.dumps(build(Path(sys.argv[1])), indent=2))
