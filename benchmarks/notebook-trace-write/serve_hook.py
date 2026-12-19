"""Attach the cost clocks and the original protobuf timing hook before the notebook starts."""

import os
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE.parent / "decision-timing/rpc-boundaries"),
    str(HERE.parent / "practice-cpu-share"),
    os.environ["SDCP_PRACTICE_RPC_PROJECT"],
    os.environ["SDCP_PRACTICE_RPC_OFFICIAL"],
]
import rpc_probe
import wire
from journal import observe_collections, writer

folder = Path(os.environ["SDCP_PRACTICE_RPC_TRACE"])
observe_collections(folder)
rpc_probe.notebook(record=writer(folder, os.environ["SDCP_MAZE_TRACE_WRITER"]))
wire.install_server()
runpy.run_path(
    str(Path(os.environ["SDCP_PRACTICE_RPC_PROJECT"]) / "practice_notebook.py"), run_name="__main__"
)
