"""Run ordinary test discovery on the three exact contest builds, in isolated copies."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def verify(project, study, kit, output, host):
    if not (kit / "gga/protocol.py").is_file():
        raise FileNotFoundError(kit / "gga/protocol.py")
    corrected = study / "route-only"
    ids = json.loads((corrected / "build.json").read_bytes())
    failed = json.loads((study / "build.json").read_bytes())
    helper = project / "notebook_imports.py"
    test = project / "tests/test_notebook_imports.py"
    result = dict(host=host, checker=digest(helper), test=digest(test), builds={})
    output.mkdir(parents=True, exist_ok=True)
    for role, book, expected in [
        ("selected", corrected / "parent.ipynb", ids["parent"]),
        ("failed", study / "candidate.ipynb", failed["candidate"]),
        ("corrected", corrected / "candidate.ipynb", ids["candidate"]),
    ]:
        assert digest(book) == expected
        (agent,) = [
            cell
            for cell in json.loads(book.read_bytes())["cells"]
            if cell["id"] == "agent"
        ]
        assert agent["source"][0] == "%%writefile agent.py\n"
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            stage = root / "source"
            shutil.copytree(
                corrected / "source",
                stage,
                ignore=shutil.ignore_patterns("__pycache__"),
            )
            (stage / "agent.py").write_text("".join(agent["source"][1:]))
            shutil.copy2(helper, stage / helper.name)
            shutil.copy2(test, stage / "tests" / test.name)
            built = root / "rebuilt.ipynb"
            subprocess.run(
                [sys.executable, "build_submission.py", built], cwd=stage, check=True
            )
            assert digest(built) == expected
            proc = subprocess.run(
                [sys.executable, "-m", "unittest", "discover", "-s", "tests"],
                cwd=stage,
                env=dict(os.environ, PYTHONPATH=str(kit)),
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
            )
        (output / (role + ".log")).write_text(proc.stdout)
        count = re.search(r"^Ran (\d+) tests in [\d.]+s$", proc.stdout, re.M)
        assert count, proc.stdout[-1200:]
        missing = []
        if role == "failed":
            assert proc.returncode == 1 and proc.stdout.rstrip().endswith(
                "FAILED (failures=1)"
            ), proc.stdout
            assert "FAIL: test_current_notebook_resolves_named_imports" in proc.stdout
            missing = ["jpeg_rows.MazeBoardFilter"]
            assert json.dumps(missing) in proc.stdout
        else:
            assert proc.returncode == 0 and proc.stdout.rstrip().endswith("OK"), (
                proc.stdout
            )
        result["builds"][role] = dict(
            notebook=expected,
            tests=int(count[1]),
            exit=proc.returncode,
            missing=missing,
        )
    (output / "suite-results.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("study", type=Path)
    parser.add_argument("kit", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("host", choices=("mac", "linux"))
    args = parser.parse_args()
    verify(
        args.project.resolve(),
        args.study.resolve(),
        args.kit.resolve(),
        args.output.resolve(),
        args.host,
    )
