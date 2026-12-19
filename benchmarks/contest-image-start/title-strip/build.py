"""Verify that the normal builder changed only the agent cell in the installed notebook."""
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path


def build(project, original, output):
    root = Path(__file__).resolve().parent
    ids = json.loads((root / "identity.json").read_bytes())
    parent = original.read_bytes()
    assert sha256(parent).hexdigest() == ids["parent"]
    book = json.loads(parent)
    cell, = [c for c in book["cells"] if c["id"] == "agent"]
    header, before = "".join(cell["source"]).split("\n", 1)
    assert header == "%%writefile agent.py" and sha256(before.encode()).hexdigest() == ids["parent_agent"]
    source = project / "agent.py"
    if source.read_bytes() == before.encode():
        subprocess.run(["patch", "-p1", "-i", str(root / "title-strip.patch")], cwd=project, check=True)
    after = source.read_bytes()
    assert sha256(after).hexdigest() == ids["candidate_agent"]
    subprocess.run([sys.executable, str(project / "build_submission.py"), str(output)], check=True)
    cell["source"] = (header + "\n" + after.decode()).splitlines(keepends=True)
    raw = output.read_bytes()
    assert raw == (json.dumps(book, indent=1) + "\n").encode()
    assert sha256(raw).hexdigest() == ids["candidate"]


if __name__ == "__main__":
    build(*(Path(value).resolve() for value in sys.argv[1:]))
