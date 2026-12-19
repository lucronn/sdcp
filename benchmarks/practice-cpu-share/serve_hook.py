"""Start the original practice notebook with a clock on its real response serializer."""
import os
from pathlib import Path
import runpy
import sys

sys.path[:0] = [os.environ[key] for key in
                ("SDCP_ORIGINAL_RPC_PROBE", "SDCP_PRACTICE_RPC_PROJECT", "SDCP_PRACTICE_RPC_OFFICIAL")]
# This file shares a basename with the original hook; only module imports use
# the original probe directory.
import rpc_probe
import wire

rpc_probe.notebook()
wire.install_server()
runpy.run_path(str(Path(os.environ["SDCP_PRACTICE_RPC_PROJECT"]) / "practice_notebook.py"), run_name="__main__")
