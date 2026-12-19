"""Identify the normal builder, native helpers and suite that produced this host's pass."""

import json
import platform
import re
import sys
from hashlib import sha256
from pathlib import Path


def collect(project, book, log):
    text = log.read_text()
    match = re.search(r"Ran (\d+) tests in ([\d.]+)s\s+OK\s*$", text)
    assert match
    tests = sorted((project / "tests").rglob("test*.py"))
    source = b"".join(
        p.relative_to(project).as_posix().encode() + b"\0" + p.read_bytes() + b"\0"
        for p in tests
    )
    native = sorted(p.name for p in project.glob("*_v1.so"))
    assert len(native) == 6
    return {
        "notebook": sha256(book.read_bytes()).hexdigest(),
        "agent": sha256((project / "agent.py").read_bytes()).hexdigest(),
        "builder": sha256((project / "build_submission.py").read_bytes()).hexdigest(),
        "suite_sha256": sha256(source).hexdigest(),
        "suite_files": len(tests),
        "tests": int(match[1]),
        "seconds": float(match[2]),
        "suite_log_sha256": sha256(log.read_bytes()).hexdigest(),
        "available_native_helpers": native,
        "python": platform.python_version(),
        "platform": platform.system(),
        "machine": platform.machine(),
    }


if __name__ == "__main__":
    print(json.dumps(collect(*(Path(v) for v in sys.argv[1:])), indent=2))
