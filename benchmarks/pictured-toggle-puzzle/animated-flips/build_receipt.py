"""Verify a staged ordinary build and record the complete contestant test result."""
from hashlib import sha256
import json
from pathlib import Path
import platform
import re
import sys


def receipt(project, notebook, suite, identity):
    ids = json.loads(identity.read_bytes())
    raw = notebook.read_bytes()
    assert raw == (project / "rebuilt.ipynb").read_bytes()
    assert sha256(raw).hexdigest() == ids["candidate"]
    for cell in json.loads(raw)["cells"]:
        text = "".join(cell["source"])
        if text.startswith("%%writefile "):
            header, body = text.split("\n", 1)
            assert (project / header.split(" ", 1)[1]).read_bytes() == body.encode()
    report = suite.read_text().strip()
    result = re.search(r"Ran (\d+) tests in ([\d.]+)s\s+OK$", report)
    assert result and report.splitlines()[0] == "." * int(result[1])
    tests = sorted(p for p in (project / "tests").rglob("*") if p.is_file()
                   and "__pycache__" not in p.parts and not p.name.startswith("."))
    files = {str(p.relative_to(project)): sha256(p.read_bytes()).hexdigest() for p in tests}
    return {
        "candidate": ids["candidate"], "ordinary_builder": sha256((project/"build_submission.py").read_bytes()).hexdigest(),
        "helper": sha256((project/"tile_toggle.py").read_bytes()).hexdigest(),
        "suite_files": len(files), "suite_manifest_sha256": sha256(json.dumps(files, sort_keys=True).encode()).hexdigest(),
        "tests_passed": int(result[1]), "elapsed_seconds": float(result[2]),
        "python": platform.python_version(), "platform": platform.system(), "machine": platform.machine(),
    }


if __name__ == "__main__":
    print(json.dumps(receipt(*map(Path, sys.argv[1:])), indent=2))
