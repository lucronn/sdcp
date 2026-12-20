"""Run both archived games and keep every fresh-process CPU and allocation observation."""

from hashlib import sha256
import json
import gzip
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def materialize(notebook, runtime, native):
    raw = json.loads(notebook.read_bytes())
    runtime.mkdir()
    for cell in raw["cells"]:
        code = "".join(cell["source"])
        if code.startswith("%%writefile "):
            header, text = code.split("\n", 1)
            filename = header.removeprefix("%%writefile ")
            assert filename == Path(filename).name
            (runtime / filename).write_text(text)
    for helper in native.glob("*.so"):
        shutil.copy2(helper, runtime / helper.name)


def run(repo, study, project, sdk, host):
    ids = json.loads((study / "identity.json").read_bytes())
    books = {
        "parent": project / "runs/verified-notebooks/current.ipynb",
        "candidate": study / "candidate.ipynb",
    }
    expected = {"parent": ids["parent_agent"], "candidate": ids["agent"]}
    result = dict(
        host=host,
        system=platform.system(),
        python=platform.python_version(),
        roles={},
        pairs=[],
    )
    paths = {}
    for role, book in books.items():
        assert sha256(book.read_bytes()).hexdigest() == ids[role]
        paths[role] = study / ("runtime-" + role)
        materialize(book, paths[role], study / "project")
        assert (
            sha256((paths[role] / "agent.py").read_bytes()).hexdigest()
            == expected[role]
        )
        result["roles"][role] = dict(
            agent=expected[role],
            native=sorted(p.name for p in paths[role].glob("*.so")),
            workloads={},
            diagnostics={},
        )
    for board in ("april-11", "june-08"):
        files = {}
        for role, runtime in paths.items():
            out = study / (host + "-" + role + "-" + board + ".json.gz")
            subprocess.run(
                [sys.executable, HERE / "capture.py", repo, runtime, sdk, out, board],
                check=True,
            )
            data = gzip.decompress(out.read_bytes())
            files[role] = data
            result["roles"][role]["workloads"][board] = sha256(data).hexdigest()
        assert files["parent"] == files["candidate"], board

    def measure(role, board, mode):
        data = study / (host + "-parent-" + board + ".json.gz")
        sample = json.loads(
            subprocess.check_output(
                [sys.executable, HERE / "measure.py", paths[role], data, mode]
            )
        )
        assert sample["agent"] == expected[role]
        return sample

    for i in range(7):
        order = ["parent", "candidate"] if i % 2 == 0 else ["candidate", "parent"]
        pair = {role: measure(role, "april-11", "cpu")["cpu_ns"] for role in order}
        result["pairs"].append(dict(order=order, cpu_ns=pair))
    for role, runtime in paths.items():
        for board in ("april-11", "june-08"):
            result["roles"][role]["diagnostics"][board] = {
                mode: measure(role, board, mode) for mode in ("normal", "memory")
            }
        tests = (
            repo
            / "benchmarks/decision-timing/decision-thread-gc/maze-passages/room_scores.py"
        )
        with (study / (host + "-" + role + "-small-rooms.txt")).open("x") as log:
            subprocess.run(
                [sys.executable, tests],
                env=dict(os.environ, PYTHONPATH=str(runtime)),
                stdout=log,
                stderr=subprocess.STDOUT,
                check=True,
            )
    (study / (host + "-pairs.json")).write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:5]), sys.argv[5])
