"""Use the original parent and let it start the released notebook child across a runner upgrade."""
from argparse import Namespace
from datetime import date
import importlib.util
from pathlib import Path
import sys

def run(original,project,official,notebook,output):
    sys.path[:0]=[str(project),str(official)]
    spec=importlib.util.spec_from_file_location('previous_practice_runner',original)
    runner=importlib.util.module_from_spec(spec)
    sys.modules[spec.name]=runner
    spec.loader.exec_module(runner)
    # The old parent's subprocess command still runs the on-disk entry point.
    runner.__file__=str(project/'practice_notebook.py')
    options=Namespace(notebook=notebook,output=output,games='cavebots',minutes=.15,
                      hash_frames=True,cave_digs=True,profile_decisions=True,reuse_tool_catalog=True,
                      maze_motion=False,practice_date=date(2026,3,11))
    runner.practice(options,official)

if __name__=='__main__':
    run(*[Path(v).resolve() for v in sys.argv[1:]])
