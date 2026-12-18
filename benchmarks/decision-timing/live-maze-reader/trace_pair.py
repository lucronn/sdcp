"""Run the selected participant in the local organizer gateway with a maze clock."""
from argparse import Namespace
import os
from pathlib import Path
import sys


def main(project, official, notebook, output):
    sys.path[:0] = [str(project), str(official)]
    import practice_notebook

    os.environ.update(SDCP_MAZE_PROJECT=str(project), SDCP_MAZE_OFFICIAL=str(official))
    practice_notebook.__file__ = str(Path(__file__).with_name("serve_stages.py"))
    options = Namespace(notebook=notebook, output=output, games="off_line,blarglike",
                        minutes=.5, hash_frames=True, profile_decisions=True, cave_digs=False,
                        maze_motion=False, practice_date=None, reuse_tool_catalog=True)
    practice_notebook.practice(options, official)


if __name__ == "__main__":
    main(*(Path(arg).resolve() for arg in sys.argv[1:]))
