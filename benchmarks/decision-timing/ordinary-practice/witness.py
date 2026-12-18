"""Run the existing independent gateway and notebook clock observers on the same calls."""
import argparse
from datetime import date
import os
from pathlib import Path
import sys
from uuid import uuid4


def run(project, official, notebook, output, probe, games):
    sys.path[:0] = [str(project), str(official), str(probe)]
    import practice_notebook
    from rpc_probe import gateway

    trace = output.with_name(output.name + '-trace')
    trace.mkdir()
    os.environ.update(SDCP_PRACTICE_RPC_PROJECT=str(project), SDCP_PRACTICE_RPC_OFFICIAL=str(official),
                      SDCP_PRACTICE_RPC_SESSION=uuid4().hex, SDCP_PRACTICE_RPC_TRACE=str(trace))
    practice_notebook.__file__ = str(probe/'serve_hook.py')
    ordinary = practice_notebook.run_games

    def observed(*args, **kwargs):
        gateway()
        return ordinary(*args, **kwargs)

    practice_notebook.run_games = observed
    options = argparse.Namespace(notebook=notebook, output=output, games=games, minutes=.5,
                                 hash_frames=True, cave_digs=True, maze_motion=False, profile_decisions=True,
                                 practice_date=date(2026,3,11), reuse_tool_catalog=True)
    practice_notebook.practice(options, official)


if __name__=='__main__':
    run(*(Path(v).resolve() for v in sys.argv[1:-1]),sys.argv[-1])
