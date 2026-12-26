"""Run the complete two-course Ubuntu comparison with the optimized notebook."""
from pathlib import Path
from runpy import run_path
import sys

HERE=Path(__file__).resolve().parent
if __name__=="__main__":
    native=run_path(str(HERE.parents[1]/"native.py"))["native"]
    builder=run_path(str(HERE/"build.py"))["build"]
    native(Path(sys.argv[1]).resolve(),parent_study=HERE.parent,trial_study=HERE,
           release="native-flight-restart",builder=builder)
