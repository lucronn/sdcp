"""Collect handler clocks while serving the frozen contestant unchanged."""
import os
import runpy
import sys
from pathlib import Path
from sched_probe import install
from rpc_probe import notebook

project = Path(os.environ["SDCP_PRACTICE_RPC_PROJECT"])
sys.path[:0] = [str(project), os.environ["SDCP_PRACTICE_RPC_OFFICIAL"]]
install()
notebook()
runpy.run_path(str(project / "practice_notebook.py"), run_name="__main__")
