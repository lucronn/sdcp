"""Launch the normal local inference server with a clock around its loaded participant."""
import os
from contextlib import ExitStack
from pathlib import Path
import runpy
import sys

from maze_clock import install

project = Path(os.environ["SDCP_MAZE_PROJECT"])
sys.path[:0] = [str(project), os.environ["SDCP_MAZE_OFFICIAL"]]
from kaggle_evaluation.gga import gga_inference_server

with ExitStack() as files:
    stream = files.enter_context(Path("maze-stages.jsonl").open("x", buffering=1))
    if os.getenv("SDCP_NORMALIZE_LINES") == "1":
        from normalize_lines import install_lines
        lines = files.enter_context(Path("normalize-lines.jsonl").open("x", buffering=1))
        install_lines(gga_inference_server, lines)
    install(gga_inference_server, stream)
    runpy.run_path(str(project / "practice_notebook.py"), run_name="__main__")
