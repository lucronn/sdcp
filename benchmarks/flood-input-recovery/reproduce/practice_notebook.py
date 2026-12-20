"""The unprofiled notebook server and listener used by the Flood experiment."""

import hashlib
import json
import os
from pathlib import Path
import sys
import time


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def serve_notebook(notebook):
    from IPython.core.interactiveshell import InteractiveShell
    from kaggle_evaluation.core import relay
    from kaggle_evaluation.gga import gga_inference_server

    # The file may be rebuilt while a game runs. Fingerprint the same bytes
    # that supply the cells, and carry that identity in the startup receipt.
    payload = notebook.read_bytes()
    notebook_hash = hashlib.sha256(payload).hexdigest()
    cells = json.loads(payload)["cells"]
    del payload

    gga_inference_server.DEFAULT_SUBMISSION_DIR = Path.cwd()
    # The evaluation package normally binds all interfaces in its own container.
    # Practice notebooks get an OS-assigned loopback port, including concurrent runs.
    real_start = relay._Server.start

    def bind_local(server, address):
        server.practice_port = server._server.add_insecure_port("127.0.0.1:0")
        return server.practice_port

    def start_local(server):
        real_start(server)
        path = Path("listening.tmp")
        ready = {
            "port": server.practice_port,
            "pid": os.getpid(),
            "notebook_sha256": notebook_hash,
        }
        write_json(path, ready)
        path.replace("listening.json")

    relay._Server.add_insecure_port = bind_local
    relay._Server.start = start_local
    shell = InteractiveShell.instance()
    for cell in cells:
        if cell["cell_type"] == "code":
            shell.run_cell("".join(cell["source"])).raise_error()


def wait_for_server(proc, folder):
    ready = folder / "listening.json"
    deadline = time.monotonic() + 120
    while not ready.is_file():
        if proc.poll() is not None:
            raise RuntimeError(
                f"Notebook exited with status {proc.returncode}. See {folder / 'server.log'}"
            )
        if time.monotonic() >= deadline:
            raise TimeoutError(f"Notebook did not start. See {folder / 'server.log'}")
        time.sleep(0.1)
    server = read_json(ready)
    if server["pid"] != proc.pid:
        raise RuntimeError("Notebook listener belongs to a different process")
    return server["port"], server["notebook_sha256"]


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "--serve":
        raise SystemExit("usage: practice_notebook.py --serve FILE.ipynb")
    serve_notebook(Path(sys.argv[2]))
