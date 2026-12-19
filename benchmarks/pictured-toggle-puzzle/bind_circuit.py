"""Bind the served notebook, its exact contestant modules and the organizer output."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys


def bind(notebook, run, identity, output):
    raw = notebook.read_bytes()
    expected = json.loads(identity.read_bytes())
    digest = sha256(raw).hexdigest()
    listener = json.loads((run / "notebook/listening.json").read_bytes())
    assert digest == expected["candidate"] == listener["notebook_sha256"]
    practice = (run / "practice.json").read_bytes()
    assert json.loads(practice)["notebook_sha256"] == digest
    modules = {}
    for cell in json.loads(raw)["cells"]:
        text = "".join(cell["source"])
        if not text.startswith("%%writefile "):
            continue
        header, source = text.split("\n", 1)
        name = header.split(" ", 1)[1]
        assert Path(name).name == name and name not in modules
        assert source.encode() == (run / "notebook" / name).read_bytes()
        modules[name] = sha256(source.encode()).hexdigest()
    assert modules["agent.py"] == expected["candidate_agent"]
    assert modules.get("tile_toggle.py") == expected.get("module")
    data = {
        "notebook": digest,
        "modules": modules,
        "practice_sha256": sha256(practice).hexdigest(),
        "submission_sha256": sha256((run / "submission.parquet").read_bytes()).hexdigest(),
    }
    output.with_name("practice.json.gz").write_bytes(gzip.compress(practice, mtime=0))
    output.write_text(json.dumps(data, indent=2) + "\n")


if __name__ == "__main__":
    bind(*map(Path, sys.argv[1:]))
