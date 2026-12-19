"""Build the trial from an isolated copy of the ordinary contestant project."""
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

PARENT = "ed44c1c22e7d204c2e011352a31a965731424e459b55f596f20c6733625e66de"


def digest(data):
    return sha256(data).hexdigest()


def build(project, parent, output):
    original = parent.read_bytes()
    assert digest(original) == PARENT
    book = json.loads(original)
    cell, = [c for c in book["cells"] if c["id"] == "agent"]
    header, before = "".join(cell["source"]).split("\n", 1)
    marker = "    def __init__(self):\n        self.dungeon = DungeonNavigator()\n"
    assert header == "%%writefile agent.py" and before.count(marker) == 1
    source = project / "agent.py"
    replacement = marker.replace("        self.dungeon", "        Image.preinit()\n        self.dungeon")
    after = before.replace(marker, replacement)
    assert source.read_bytes() in (before.encode(), after.encode())
    source.write_text(after)
    generated = project / "rebuilt.ipynb"
    subprocess.run([sys.executable, str(project / "build_submission.py"), str(generated)], check=True)
    child = generated.read_bytes()
    cell["source"] = (header + "\n" + after).splitlines(keepends=True)
    assert child == (json.dumps(book, indent=1) + "\n").encode()
    assert not output.exists() or output.read_bytes() == child
    output.write_bytes(child)
    return {"parent": PARENT, "parent_agent": digest(before.encode()), "candidate": digest(child),
            "candidate_agent": digest(after.encode()), "module": digest((project / "tile_toggle.py").read_bytes())}


if __name__ == "__main__":
    print(json.dumps(build(*map(Path, sys.argv[1:])), indent=2))
