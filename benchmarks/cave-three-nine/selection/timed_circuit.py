"""Run the same four organizer games with the existing passive practice RPC clocks."""

import argparse
import os
import sys
from datetime import date
from pathlib import Path
from uuid import uuid4

PROBE = Path(__file__).resolve().parents[2] / "decision-timing/rpc-boundaries"


def run(project, official, notebook, output):
    sys.path[:0] = [str(project), str(official), str(PROBE)]
    import practice_notebook
    from rpc_probe import gateway

    trace = output.with_name(output.name + "-trace")
    trace.mkdir()
    os.environ.update(
        SDCP_PRACTICE_RPC_PROJECT=str(project),
        SDCP_PRACTICE_RPC_OFFICIAL=str(official),
        SDCP_PRACTICE_RPC_SESSION=uuid4().hex,
        SDCP_PRACTICE_RPC_TRACE=str(trace),
    )
    practice_notebook.__file__ = str(PROBE / "serve_hook.py")
    normal = practice_notebook.run_games

    def timed_games(*args, **kwargs):
        gateway()
        return normal(*args, **kwargs)

    practice_notebook.run_games = timed_games
    options = argparse.Namespace(
        notebook=notebook,
        output=output,
        games="all",
        minutes=0.5,
        hash_frames=True,
        cave_digs=True,
        maze_motion=False,
        profile_decisions=True,
        practice_date=date(2026, 3, 11),
        reuse_tool_catalog=True,
    )
    practice_notebook.practice(options, official)


if __name__ == "__main__":
    run(*(Path(arg).resolve() for arg in sys.argv[1:]))
