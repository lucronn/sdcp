"""Run the unchanged frozen maze player with either notebook trace writer."""

from datetime import date
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
RPC = HERE.parent / "decision-timing/rpc-boundaries"
WIRE = HERE.parent / "practice-cpu-share"
sys.path[:0] = [str(RPC), str(WIRE)]
import rpc_probe
import trace_race
import wire
from journal import expand


def main(mode, project, official, notebook, run):
    if mode not in ("text", "fixed"):
        raise ValueError(mode)
    digest = sha256(notebook.read_bytes()).hexdigest()
    assert digest == "b97c4859c12bda3a5866e28c88f2c07d55bf1e3e12b53c5bdaa8394cdd60f29b"
    os.environ["SDCP_MAZE_TRACE_WRITER"] = mode

    def gateway():
        rpc_probe.gateway()
        wire.install_client()

    trace_race.gateway = gateway
    trace_race.__file__ = str(HERE / "trace.py")
    trace_race.main(
        project,
        official,
        notebook,
        run,
        game="blarglike",
        practice_date=date(2026, 7, 23),
        reuse_tool_catalog=True,
    )
    folder = run.parent / (run.name + "-trace")
    if mode == "fixed":
        expand(folder)
    (folder / "writer.json").write_text(json.dumps({"writer": mode, "notebook": digest}) + "\n")


if __name__ == "__main__":
    main(sys.argv[1], *(Path(s).resolve() for s in sys.argv[2:]))
