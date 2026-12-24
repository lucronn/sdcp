"""Show the complete wider game with the early and revised two-paddle readers."""
from pathlib import Path
from runpy import run_path
import sys

HERE=Path(__file__).resolve().parent
if __name__=="__main__":
    previous,trial,scores,movie=map(Path,sys.argv[1:])
    render=run_path(str(HERE.parent/'film.py'))['render']
    render(trial.parent,scores,movie,before=previous,after=trial,layout='wide')
