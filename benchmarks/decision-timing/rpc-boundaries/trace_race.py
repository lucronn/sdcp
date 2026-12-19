"""Run one bounded official practice race, measuring each side of its normal RPC."""
from argparse import Namespace
from pathlib import Path
import os
import sys
from uuid import uuid4
from rpc_probe import gateway

def main(project,official,notebook,output,*,game='off_line',practice_date=None,reuse_tool_catalog=False):
    sys.path[:0]=[str(project),str(official)]
    import practice_notebook
    trace=output.parent/(output.name+'-trace')
    trace.mkdir()
    os.environ.update(SDCP_PRACTICE_RPC_PROJECT=str(project),SDCP_PRACTICE_RPC_OFFICIAL=str(official),
                      SDCP_PRACTICE_RPC_SESSION=uuid4().hex,SDCP_PRACTICE_RPC_TRACE=str(trace))
    practice_notebook.__file__=str(Path(__file__).with_name('serve_hook.py'))
    run=practice_notebook.run_games
    def run_timed(*args,**kwargs):
        gateway()
        return run(*args,**kwargs)
    practice_notebook.run_games=run_timed
    opts=Namespace(notebook=notebook,output=output,games=game,minutes=.5,hash_frames=True,
                   profile_decisions=True,cave_digs=False,maze_motion=False,practice_date=practice_date,
                   reuse_tool_catalog=reuse_tool_catalog)
    practice_notebook.practice(opts,official)
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
