"""Install the notebook-side clock before starting the unmodified local practice server."""
import os
from pathlib import Path
import runpy
import sys
from rpc_probe import notebook

project=Path(os.environ['SDCP_PRACTICE_RPC_PROJECT'])
sys.path[:0]=[str(project),os.environ['SDCP_PRACTICE_RPC_OFFICIAL']]
notebook()
runpy.run_path(str(project/'practice_notebook.py'),run_name='__main__')
