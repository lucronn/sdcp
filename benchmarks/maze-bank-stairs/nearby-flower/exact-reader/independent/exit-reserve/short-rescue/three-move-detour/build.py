"""Build an isolated three-move stair detour from the rejected April 17 challenger."""
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def build(parent, destination):
    original = parent.read_bytes()
    previous = json.loads((HERE.parent / "identity.json").read_bytes())
    assert sha256(original).hexdigest() == previous["candidate"]
    notebook = json.loads(original)
    cell, = [c for c in notebook["cells"] if c["id"] == "agent"]
    magic, source = "".join(cell["source"]).split("\n", 1)
    assert sha256(source.encode()).hexdigest() == previous["agent_sha256"]
    before = """            if cells[neighbor] == 'f' and success_after(destination, neighbor, 3) > 0:
                return proposed
    return exit_key"""
    after = before.replace("    return exit_key", """        # Three moves out, three back and the exit must leave positive charge.
        if charge > 7 and any(cell == 'f' and success_after(destination, tile, 3) > 0
                              for tile, cell in enumerate(cells)):
            return proposed
    return exit_key""")
    assert source.count(before) == 1
    source = source.replace(before, after)
    compile(source, "agent.py", "exec")
    cell["source"] = (magic + "\n" + source).splitlines(keepends=True)
    raw = (json.dumps(notebook, indent=1) + "\n").encode()
    destination.write_bytes(raw)
    return dict(parent=previous["candidate"], candidate=sha256(raw).hexdigest(), agent_sha256=sha256(source.encode()).hexdigest())


if __name__ == "__main__":
    print(json.dumps(build(*(Path(a) for a in sys.argv[1:])), indent=2))
